# backend/llm.py
# LLM loader with optional LoRA merge support
# - If MERGED_MODEL_DIR exists, loads it.
# - Else if LORA_ADAPTER_ID and BASE_MODEL_ID are provided, loads base+adapter.
# - Optionally merges and saves to MERGED_MODEL_DIR when LORA_MERGE_ON_START=true.

import os
from typing import Optional

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, TextGenerationPipeline
from peft import PeftModel

# ==============================
# Environment variables
# ==============================
HF_TOKEN: Optional[str] = os.environ.get("HF_TOKEN") or None
BASE_MODEL_ID: str = os.environ.get("BASE_MODEL_ID", os.environ.get("TEXT_BASE", ""))
LORA_ADAPTER_ID: str = os.environ.get("LORA_ADAPTER_ID", "")
MERGED_MODEL_DIR: str = os.environ.get(
    "MERGED_MODEL_DIR",
    os.path.join(os.path.dirname(__file__), "models_store", "merged"),
)
USE_8BIT: bool = os.environ.get("USE_8BIT", "false").lower() == "true"
MERGE_ON_START: bool = os.environ.get("LORA_MERGE_ON_START", "true").lower() == "true"

_DEVICE_MAP = "auto"
_DTYPE = torch.float16 if torch.cuda.is_available() else torch.float32

_tokenizer: Optional[AutoTokenizer] = None
_model: Optional[AutoModelForCausalLM] = None
_pipe: Optional[TextGenerationPipeline] = None


# ==============================
# Internal helpers
# ==============================
def _resolve_kwargs():
    """Common kwargs for from_pretrained"""
    kw = dict(
        device_map=_DEVICE_MAP,
        torch_dtype=_DTYPE,
        trust_remote_code=True,
        token=HF_TOKEN,  # use_auth_token is deprecated; token works with huggingface_hub>=0.23
    )
    if USE_8BIT:
        try:
            import bitsandbytes  # noqa: F401
            kw.update(load_in_8bit=True)
        except Exception:
            # bitsandbytes not available; ignore
            pass
    return kw


def _load_merged_if_exists():
    """Load already-merged model from MERGED_MODEL_DIR if present."""
    if (
        MERGED_MODEL_DIR
        and os.path.isdir(MERGED_MODEL_DIR)
        and os.path.exists(os.path.join(MERGED_MODEL_DIR, "config.json"))
    ):
        tok = AutoTokenizer.from_pretrained(MERGED_MODEL_DIR, use_fast=True, token=HF_TOKEN)
        mdl = AutoModelForCausalLM.from_pretrained(MERGED_MODEL_DIR, **_resolve_kwargs())
        return tok, mdl
    return None, None


def _load_base_plus_lora():
    """Load base model and attach LoRA adapter."""
    assert BASE_MODEL_ID, "BASE_MODEL_ID must be set"
    assert LORA_ADAPTER_ID, "LORA_ADAPTER_ID must be set"
    tok = AutoTokenizer.from_pretrained(BASE_MODEL_ID, use_fast=True, token=HF_TOKEN)
    base = AutoModelForCausalLM.from_pretrained(BASE_MODEL_ID, **_resolve_kwargs())
    lora = PeftModel.from_pretrained(base, LORA_ADAPTER_ID, token=HF_TOKEN)
    return tok, lora


def _maybe_merge_and_save(peft_model: PeftModel, tokenizer: AutoTokenizer, save_dir: str):
    """Merge LoRA into base weights and save; fallback to adapter if merge fails or disabled."""
    if not MERGE_ON_START:
        return peft_model  # use adapter at runtime
    try:
        merged = peft_model.merge_and_unload()
        os.makedirs(save_dir, exist_ok=True)
        merged.save_pretrained(save_dir, safe_serialization=True)
        tokenizer.save_pretrained(save_dir)
        return merged
    except Exception:
        # Fallback to adapter model at runtime
        return peft_model


# ==============================
# Public API
# ==============================
def init_pipeline():
    """Initialize global tokenizer/model/pipeline according to env settings."""
    global _tokenizer, _model, _pipe

    # 1) Try already-merged directory
    tok, mdl = _load_merged_if_exists()

    # 2) Load base + LoRA (optionally merge)
    if tok is None:
        if LORA_ADAPTER_ID and BASE_MODEL_ID:
            tok, mdl = _load_base_plus_lora()
            if isinstance(mdl, PeftModel) and MERGE_ON_START:
                mdl = _maybe_merge_and_save(mdl, tok, MERGED_MODEL_DIR)
        else:
            # 3) Fallback to base only
            assert BASE_MODEL_ID, "No model specified. Set BASE_MODEL_ID or prepare MERGED_MODEL_DIR."
            tok = AutoTokenizer.from_pretrained(BASE_MODEL_ID, use_fast=True, token=HF_TOKEN)
            mdl = AutoModelForCausalLM.from_pretrained(BASE_MODEL_ID, **_resolve_kwargs())

    _tokenizer, _model = tok, mdl
    _pipe = TextGenerationPipeline(
        model=_model,
        tokenizer=_tokenizer,
        device=0 if torch.cuda.is_available() else -1,
    )


def build_prompt(query: str, context: str = "") -> str:
    """Simple Korean prompt template for CalMate."""
    sys = "당신은 한국어 일정 비서 CalMate입니다. 질문에 간결하고 정확히 답하세요."
    ctx = f"참고 일정:\n{context}\n" if context else ""
    user = f"질문: {query}\n"
    return f"{sys}\n{ctx}{user}답변:"


def generate(query: str, context: str = "", max_new_tokens: int = 256) -> str:
    """Generate an answer using the initialized pipeline."""
    if _pipe is None:
        init_pipeline()
    prompt = build_prompt(query, context)
    out = _pipe(
        prompt,
        max_new_tokens=max_new_tokens,
        do_sample=True,
        temperature=0.6,
        top_p=0.9,
        eos_token_id=_tokenizer.eos_token_id,
    )[0]["generated_text"]
    # return only assistant part
    return out.split("답변:")[-1].strip()


def shutdown():
    """Free GPU/CPU memory (optional)."""
    global _tokenizer, _model, _pipe
    _pipe = None
    _tokenizer = None
    _model = None
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
