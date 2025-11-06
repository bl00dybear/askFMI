import torch
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    TrainingArguments,
)
from peft import LoraConfig, prepare_model_for_kbit_training, get_peft_model
from peft import AutoPeftModelForCausalLM
from datasets import load_dataset
from trl import SFTTrainer

def main():
    model_name="mistralai/mistral-7b-instruct-v0.1"

    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,                      # Activează quantizarea 4-bit
        bnb_4bit_quant_type="nf4",              # Tip quantizare: Normal Float 4-bit
        bnb_4bit_compute_dtype=torch.float16,   # Tip compute pentru layers
        bnb_4bit_use_double_quant=True,         # Double quantization pentru eficiență
    )

    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        quantization_config=bnb_config,
        device_map="auto",                     
        trust_remote_code=True,
    )

    model = prepare_model_for_kbit_training(model)

    lora_config = LoraConfig(
        r=16,                                   # Rang LoRA (dimensiunea adaptorilor)
        lora_alpha=32,                          # Factor de scalare
        target_modules=[                        # Module pe care se aplică LoRA
            "q_proj",
            "k_proj",
            "v_proj",
            "o_proj",
            "gate_proj",
            "up_proj",
            "down_proj",
        ],
        lora_dropout=0.05,                      # Dropout pentru regularizare
        bias="none",
        task_type="CAUSAL_LM",                  # Tip task: Language Modeling
    )

    # Aplică LoRA pe model
    model = get_peft_model(model, lora_config)
    model.print_trainable_parameters()         

    dataset = load_dataset("timdettmers/openassistant-guanaco", split="train")


    training_args = TrainingArguments(
        output_dir="./results",                 
        num_train_epochs=1,                     
        per_device_train_batch_size=4,          # Batch size per GPU
        gradient_accumulation_steps=4,          # Acumulare gradienți (batch efectiv=16)
        gradient_checkpointing=True,            # Salvează memorie
        optim="paged_adamw_8bit",               # Optimizer 8-bit pentru eficiență
        logging_steps=10,                       # Log la fiecare 10 steps
        save_strategy="epoch",                  # Salvează la fiecare epocă
        learning_rate=2e-4,                     # Learning rate
        fp16=True,                              # Mixed precision training
        max_grad_norm=0.3,                      # Gradient clipping
        warmup_ratio=0.03,                      # Warmup steps
        lr_scheduler_type="constant",           # Tip scheduler
        report_to="none",                       # Dezactivează logging extern (wandb, etc)
    )

    trainer = SFTTrainer(
        model=model,
        train_dataset=dataset,
        peft_config=lora_config,
        dataset_text_field="text",              # Câmpul cu text din dataset
        max_seq_length=512,                     # Lungime maximă secvență
        tokenizer=tokenizer,
        args=training_args,
        packing=False,                          # Nu combina multiple exemple
    )

    trainer.train()

    model.save_pretrained("./mistral-7b-qlora-finetuned")
    tokenizer.save_pretrained("./mistral-7b-qlora-finetuned")




    finetuned_model = AutoPeftModelForCausalLM.from_pretrained(
        "./mistral-7b-qlora-finetuned",
        device_map="auto",
        torch_dtype=torch.float16,
    )
    finetuned_tokenizer = AutoTokenizer.from_pretrained("./mistral-7b-qlora-finetuned")

    prompt = "Ce este inteligența artificială?"
    inputs = finetuned_tokenizer(prompt, return_tensors="pt").to("cuda")

    outputs = finetuned_model.generate(
        **inputs,
        max_new_tokens=100,
        temperature=0.7,
        top_p=0.9,
        do_sample=True,
    )

    generated_text = finetuned_tokenizer.decode(outputs[0], skip_special_tokens=True)
    print(f"\nPrompt: {prompt}")
    print(f"Răspuns: {generated_text}")


if __name__ == "__main__":
    main()