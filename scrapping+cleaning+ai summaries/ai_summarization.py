# ============================================================
# LIMEOX PROJECT
# AI NEWS ARTICLE SUMMARIZATION
# MODEL: QWEN 2.5 3B INSTRUCT
# DATASET: 69,891 ARTICLES
# ============================================================

import os
import gc
import torch
import pandas as pd

from tqdm.auto import tqdm
from transformers import (
    AutoTokenizer,
    AutoModelForCausalLM
)

from google.colab import drive

# ============================================================
# 1. MOUNT GOOGLE DRIVE
# ============================================================

drive.mount('/content/drive')

# ============================================================
# 2. CONFIGURATION
# ============================================================

MODEL_NAME = "Qwen/Qwen2.5-3B-Instruct"

BASE_DIR = "/content/drive/MyDrive/AI_Summarization"

INPUT_FILE = os.path.join(
    BASE_DIR,
    "articles_clean.csv"
)

OUTPUT_FILE = os.path.join(
    BASE_DIR,
    "articles_ai_summaries_final.csv"
)

TEST_FILE = os.path.join(
    BASE_DIR,
    "articles_ai_summaries_improved_test.csv"
)

TEMP_FILE = OUTPUT_FILE + ".tmp"

BATCH_SIZE = 8

CHECKPOINT_EVERY = 25

MAX_INPUT_LENGTH = 1024

MAX_NEW_TOKENS = 128

# ============================================================
# 3. GPU CONFIGURATION
# ============================================================

if not torch.cuda.is_available():
    raise RuntimeError("CUDA GPU is not available!")

DEVICE = "cuda"

print("GPU:", torch.cuda.get_device_name(0))

print(
    "GPU Memory:",
    round(
        torch.cuda.get_device_properties(0).total_memory
        / 1024**3, 2
    ),
    "GB"
)

# ============================================================
# 4. LOAD DATASET
# ============================================================

print("\nLoading dataset...")

if os.path.exists(OUTPUT_FILE):

    print("Existing final dataset found. Resuming...")

    df = pd.read_csv(OUTPUT_FILE)

else:

    print("Loading original dataset...")

    df = pd.read_csv(INPUT_FILE)

    if "ai_summary" not in df.columns:
        df["ai_summary"] = ""

    # Preserve previously generated 50 summaries

    if os.path.exists(TEST_FILE):

        test_df = pd.read_csv(TEST_FILE)

        if "ai_summary" in test_df.columns:

            key = (
                "guid"
                if "guid" in df.columns
                and "guid" in test_df.columns
                else "link"
            )

            if key in df.columns and key in test_df.columns:

                summary_map = (
                    test_df.dropna(subset=["ai_summary"])
                    .drop_duplicates(key)
                    .set_index(key)["ai_summary"]
                )

                existing = df["ai_summary"].fillna("").astype(str)

                mapped = df[key].map(summary_map)

                mask = existing.str.strip().eq("")

                df.loc[mask, "ai_summary"] = mapped[mask].fillna("")

# Preserve existing summaries

df["ai_summary"] = (
    df["ai_summary"]
    .fillna("")
    .astype(str)
)

print("Total Articles:", len(df))

completed = df["ai_summary"].str.strip().ne("").sum()

remaining = len(df) - completed

print("Already Completed:", completed)

print("Remaining:", remaining)

# ============================================================
# 5. LOAD TOKENIZER
# ============================================================

print("\nLoading Qwen tokenizer...")

tokenizer = AutoTokenizer.from_pretrained(
    MODEL_NAME,
    trust_remote_code=True
)

tokenizer.padding_side = "left"

if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token

# ============================================================
# 6. LOAD MODEL
# ============================================================

print("\nLoading Qwen 2.5 3B model...")

model = AutoModelForCausalLM.from_pretrained(
    MODEL_NAME,
    torch_dtype=torch.float16,
    device_map="auto",
    trust_remote_code=True,
    low_cpu_mem_usage=True
)

model.eval()

print("Model loaded successfully!")

# ============================================================
# 7. PROMPT CONFIGURATION
# ============================================================

SYSTEM_PROMPT = """
You are an expert technology news summarizer.

Write accurate, concise summaries using only
the information provided.

Do not invent facts.
"""

def create_prompt(title, article):

    messages = [

        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },

        {
            "role": "user",

            "content": (
                f"Title: {title}\n\n"
                f"Article: {article}\n\n"
                "Generate a clear and informative "
                "summary in 2-3 sentences."
            )
        }

    ]

    return tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True
    )

# ============================================================
# 8. CHECKPOINT FUNCTION
# ============================================================

def save_checkpoint():

    df.to_csv(
        TEMP_FILE,
        index=False
    )

    os.replace(
        TEMP_FILE,
        OUTPUT_FILE
    )

    print("\nCheckpoint saved successfully!")

# ============================================================
# 9. PREPARE REMAINING ARTICLES
# ============================================================

pending_indices = df.index[
    df["ai_summary"].str.strip().eq("")
].tolist()

print("\nArticles to process:", len(pending_indices))

# ============================================================
# 10. AI SUMMARIZATION
# ============================================================

total_batches = (
    len(pending_indices) + BATCH_SIZE - 1
) // BATCH_SIZE

print("\nStarting AI Summarization...")

processed_batches = 0

try:

    progress_bar = tqdm(
        range(0, len(pending_indices), BATCH_SIZE),
        total=total_batches,
        desc="Generating AI Summaries"
    )

    for start in progress_bar:

        batch_indices = pending_indices[
            start:start + BATCH_SIZE
        ]

        prompts = []

        for idx in batch_indices:

            title = str(
                df.at[idx, "title"]
            ) if pd.notna(df.at[idx, "title"]) else ""

            article = str(
                df.at[idx, "summary"]
            ) if pd.notna(df.at[idx, "summary"]) else ""

            prompts.append(
                create_prompt(title, article)
            )

        # Tokenization

        inputs = tokenizer(
            prompts,
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=MAX_INPUT_LENGTH
        )

        inputs = {
            key: value.to(DEVICE)
            for key, value in inputs.items()
        }

        # Generate summaries

        with torch.inference_mode():

            outputs = model.generate(

                **inputs,

                max_new_tokens=MAX_NEW_TOKENS,

                do_sample=False,

                pad_token_id=tokenizer.pad_token_id,

                eos_token_id=tokenizer.eos_token_id

            )

        # Extract generated tokens only

        generated_tokens = outputs[
            :, inputs["input_ids"].shape[1]:
        ]

        summaries = tokenizer.batch_decode(
            generated_tokens,
            skip_special_tokens=True
        )

        # Save summaries in dataframe

        for idx, summary in zip(
            batch_indices,
            summaries
        ):

            df.at[idx, "ai_summary"] = summary.strip()

        processed_batches += 1

        progress_bar.set_postfix(
            completed=int(
                df["ai_summary"].str.strip().ne("").sum()
            )
        )

        # Checkpoint every 200 articles

        if processed_batches % CHECKPOINT_EVERY == 0:

            save_checkpoint()

        del inputs, outputs, generated_tokens

        gc.collect()

        torch.cuda.empty_cache()

    # ========================================================
    # 11. FINAL SAVE
    # ========================================================

    save_checkpoint()

    print("\n====================================")
    print("AI SUMMARIZATION COMPLETED!")
    print("====================================")

    print("Total Articles:", len(df))

    print(
        "Completed:",
        df["ai_summary"].str.strip().ne("").sum()
    )

    print(
        "Remaining:",
        df["ai_summary"].str.strip().eq("").sum()
    )

    print("\nOutput File:")
    print(OUTPUT_FILE)

except Exception as e:

    print("\nERROR OCCURRED:", str(e))

    print("Saving current progress...")

    save_checkpoint()

    raise

finally:

    del model

    gc.collect()

    torch.cuda.empty_cache()

    print("\nGPU memory cleanup completed.")