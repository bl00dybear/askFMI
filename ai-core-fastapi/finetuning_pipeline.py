import torch
import torch_xla.core.xla_model as xm 
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    TrainingArguments,
)
from peft import LoraConfig, get_peft_model
from peft import AutoPeftModelForCausalLM
from datasets import load_dataset
from trl import SFTTrainer

def main():
    model_name = "mistralai/mistral-7b-instruct-v0.1"

    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"

    # MODIFICAT: Adăugat device_map pentru TPU
    device = xm.xla_device()
    
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        torch_dtype=torch.bfloat16,  
        trust_remote_code=True,
    )
    # model = model.to(device)  # MODIFICAT: Mutăm modelul pe TPU

    lora_config = LoraConfig(
        r=16,
        lora_alpha=32,
        target_modules=[  
            "q_proj",
            "k_proj",
            "v_proj",
            "o_proj",
            "gate_proj",
            "up_proj",
            "down_proj",
        ],
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
    )

    model = get_peft_model(model, lora_config)
    model.print_trainable_parameters()

    dataset = load_dataset("timdettmers/openassistant-guanaco", split="train")

    training_args = TrainingArguments(
        output_dir="./results-tpu",
        num_train_epochs=1,
        per_device_train_batch_size=4,
        gradient_accumulation_steps=4,
        gradient_checkpointing=False,
        optim="adamw_torch",
        logging_steps=1,
        save_strategy="epoch",
        learning_rate=2e-4,
        bf16=True,
        max_grad_norm=0.3,
        warmup_ratio=0.03,
        lr_scheduler_type="constant",
        report_to="none",
        # MODIFICAT: Adăugate setări TPU
        tpu_num_cores=8,  # TPU v4-8 are 8 core-uri
        dataloader_num_workers=4,  # Pentru paralelizare
    )

    trainer = SFTTrainer(
        model=model,
        train_dataset=dataset,
        peft_config=lora_config,
        dataset_text_field="text",
        max_seq_length=512,
        tokenizer=tokenizer,
        args=training_args,
        packing=False,
    )

    print("--- Începe antrenamentul pe TPU ---")
    trainer.train()
    
    # MODIFICAT: Sincronizare TPU înainte de salvare
    xm.mark_step()
    xm.wait_device_ops()
    
    print("--- Antrenament finalizat ---")

    model.save_pretrained("./mistral-7b-lora-finetuned-tpu")
    tokenizer.save_pretrained("./mistral-7b-lora-finetuned-tpu")

    print("--- Începe inferența pe TPU ---")

    finetuned_model = AutoPeftModelForCausalLM.from_pretrained(
        "./mistral-7b-lora-finetuned-tpu",
        torch_dtype=torch.bfloat16,  
    ).to(device)

    finetuned_tokenizer = AutoTokenizer.from_pretrained("./mistral-7b-lora-finetuned-tpu")

    prompt = "Ce este inteligența artificială?"
    inputs = finetuned_tokenizer(prompt, return_tensors="pt").to(device)

    outputs = finetuned_model.generate(
        **inputs,
        max_new_tokens=100,
        temperature=0.7,
        top_p=0.9,
        do_sample=True,
    )

    # MODIFICAT: Mutăm outputul pe CPU pentru decode
    outputs = outputs.cpu()
    
    generated_text = finetuned_tokenizer.decode(outputs[0], skip_special_tokens=True)
    print(f"\nPrompt: {prompt}")
    print(f"Răspuns: {generated_text}")


if __name__ == "__main__":
    main()