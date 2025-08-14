#!/usr/bin/env python3
"""Merge a LoRA adapter into a base model and save to MERGED_MODEL_DIR.

Usage:
  BASE_MODEL_ID=xxx LORA_ADAPTER_ID=yyy MERGED_MODEL_DIR=./merged python merge_lora.py
Optionally set HF_TOKEN, USE_8BIT=true, LORA_MERGE_ON_START=true|false
"""
import os, argparse, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel

HF_TOKEN = os.environ.get("HF_TOKEN")
BASE_MODEL_ID = os.environ.get("BASE_MODEL_ID")
LORA_ADAPTER_ID = os.environ.get("LORA_ADAPTER_ID")
MERGED_MODEL_DIR = os.environ.get("MERGED_MODEL_DIR", "./merged")

def main():
    assert BASE_MODEL_ID, "BASE_MODEL_ID must be set"
    assert LORA_ADAPTER_ID, "LORA_ADAPTER_ID must be set"
    dtype = torch.float16 if torch.cuda.is_available() else torch.float32
    tok = AutoTokenizer.from_pretrained(BASE_MODEL_ID, use_fast=True, use_auth_token=HF_TOKEN)
    base = AutoModelForCausalLM.from_pretrained(BASE_MODEL_ID, torch_dtype=dtype, device_map="auto", trust_remote_code=True, use_auth_token=HF_TOKEN)
    peft = PeftModel.from_pretrained(base, LORA_ADAPTER_ID, use_auth_token=HF_TOKEN)
    merged = peft.merge_and_unload()
    os.makedirs(MERGED_MODEL_DIR, exist_ok=True)
    merged.save_pretrained(MERGED_MODEL_DIR, safe_serialization=True)
    tok.save_pretrained(MERGED_MODEL_DIR)
    print(f"✅ Merged and saved to: {MERGED_MODEL_DIR}")

if __name__ == "__main__":
    main()