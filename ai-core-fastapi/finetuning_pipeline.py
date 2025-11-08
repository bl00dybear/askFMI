"""
Fine-tuning minimal cu LoRA implementat manual pentru TPU
Zero dependențe de trl, peft, sau Trainer
"""

import torch
import torch.nn as nn
import torch_xla.core.xla_model as xm
import torch_xla.distributed.parallel_loader as pl
from transformers import AutoModelForCausalLM, AutoTokenizer
import json
from torch.utils.data import Dataset, DataLoader
from tqdm import tqdm


class LoRALayer(nn.Module):
    """
    LoRA: Low-Rank Adaptation
    W' = W + (B @ A) * scaling
    unde A: (d, r), B: (r, d), r << d
    """
    def __init__(self, in_features, out_features, rank=8, alpha=16, dtype=torch.bfloat16):
        super().__init__()
        self.rank = rank
        self.alpha = alpha
        self.scaling = alpha / rank
        self.dtype = dtype
        
        self.lora_A = nn.Parameter(torch.zeros(in_features, rank, dtype=dtype))
        self.lora_B = nn.Parameter(torch.zeros(rank, out_features, dtype=dtype))
        
        nn.init.kaiming_uniform_(self.lora_A, a=5**0.5)
        nn.init.zeros_(self.lora_B)
        
    def forward(self, original_output, x):
        x = x.to(self.dtype)
        lora_out = (x @ self.lora_A @ self.lora_B) * self.scaling
        return original_output + lora_out


def inject_lora_into_model(model, rank=8, alpha=16, target_modules=["q_proj", "v_proj"]):
    """
    Injectează layere LoRA în model
    """
    lora_layers = {}
    model_dtype = next(model.parameters()).dtype
    
    for param in model.parameters():
        param.requires_grad = False
    
    modules_to_patch = []
    for name, module in model.named_modules():
        if any(target in name for target in target_modules):
            if isinstance(module, nn.Linear):
                modules_to_patch.append((name, module))
    
    for name, module in modules_to_patch:
        in_features = module.in_features
        out_features = module.out_features
        
        lora = LoRALayer(in_features, out_features, rank, alpha, dtype=model_dtype)
        
        safe_name = name.replace(".", "_")
        setattr(model, f"lora_{safe_name}", lora)
        lora_layers[name] = lora
        
        original_forward = module.forward
        
        def make_forward(orig_fn, lora_layer):
            def new_forward(x):
                orig_out = orig_fn(x)
                return lora_layer(orig_out, x)
            return new_forward
        
        module.forward = make_forward(original_forward, lora)
    
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    total = sum(p.numel() for p in model.parameters())
    
    print(f"LoRA injected: {len(lora_layers)} layers")
    print(f"Trainable: {trainable:,} / {total:,} ({100*trainable/total:.2f}%)")
    
    return model, lora_layers


class SimpleTextDataset(Dataset):
    """Dataset simplu pentru text"""
    def __init__(self, texts, tokenizer, max_length=256):
        self.tokenizer = tokenizer
        self.max_length = max_length
        self.texts = texts
        
    def __len__(self):
        return len(self.texts)
    
    def __getitem__(self, idx):
        text = self.texts[idx]
        
        encoded = self.tokenizer(
            text,
            truncation=True,
            max_length=self.max_length,
            padding="max_length",
            return_tensors="pt"
        )
        
        input_ids = encoded["input_ids"].squeeze(0)
        attention_mask = encoded["attention_mask"].squeeze(0)
        
        labels = input_ids.clone()
        labels[attention_mask == 0] = -100
        
        return {
            "input_ids": input_ids,
            "attention_mask": attention_mask,
            "labels": labels
        }


def train_epoch(model, dataloader, optimizer, device, grad_accum_steps=4):
    """
    Training loop manual - un epoch
    """
    model.train()
    total_loss = 0
    optimizer.zero_grad()
    
    pbar = tqdm(enumerate(dataloader), total=len(dataloader), desc="Training")
    
    for step, batch in pbar:
        input_ids = batch["input_ids"].to(device)
        attention_mask = batch["attention_mask"].to(device)
        labels = batch["labels"].to(device)
        
        outputs = model(
            input_ids=input_ids,
            attention_mask=attention_mask,
            labels=labels,
            use_cache=False
        )
        
        loss = outputs.loss / grad_accum_steps
        
        loss.backward()
        
        if (step + 1) % grad_accum_steps == 0:
            xm.optimizer_step(optimizer)
            optimizer.zero_grad()
            xm.mark_step()
        
        total_loss += loss.item() * grad_accum_steps
        pbar.set_postfix({"loss": f"{loss.item() * grad_accum_steps:.4f}"})
    
    return total_loss / len(dataloader)


def main():
    print("=" * 60)
    print("FINE-TUNING MINIMAL CU LoRA PE TPU")
    print("=" * 60)
    
    MODEL_NAME = "mistralai/Mistral-7B-Instruct-v0.1"
    MAX_LENGTH = 512
    BATCH_SIZE = 4
    GRAD_ACCUM = 4
    LEARNING_RATE = 2e-4
    NUM_EPOCHS = 3
    LORA_RANK = 16
    LORA_ALPHA = 32
    DATASET_FILE = "training_data.jsonl"
    MAX_SAMPLES = 5000
    
    device = xm.xla_device()
    print(f"\nTPU Device: {device}\n")
    
    print("Loading model and tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_NAME,
        torch_dtype=torch.bfloat16,
        device_map=None,
    )
    
    model.config.use_cache = False
    
    print("\nInjecting LoRA...")
    model, lora_layers = inject_lora_into_model(
        model,
        rank=LORA_RANK,
        alpha=LORA_ALPHA,
        target_modules=["q_proj", "v_proj", "k_proj", "o_proj"]
    )
    
    model = model.to(device)
    
    print(f"\nLoading dataset from {DATASET_FILE}...")
    
    sample_texts = []
    with open(DATASET_FILE, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            if i >= MAX_SAMPLES:
                break
            data = json.loads(line)
            sample_texts.append(data["text"])
    
    print(f"Loaded {len(sample_texts)} examples")
    
    dataset = SimpleTextDataset(sample_texts, tokenizer, MAX_LENGTH)
    
    dataloader = DataLoader(
        dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,
        num_workers=0,
    )
    
    dataloader = pl.MpDeviceLoader(dataloader, device)
    
    print("\nConfiguring optimizer...")
    trainable_params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(trainable_params, lr=LEARNING_RATE)
    
    print(f"\nStart training ({NUM_EPOCHS} epoch(s))...\n")
    
    for epoch in range(NUM_EPOCHS):
        print(f"\nEpoch {epoch + 1}/{NUM_EPOCHS}")
        avg_loss = train_epoch(model, dataloader, optimizer, device, GRAD_ACCUM)
        print(f"Average Loss: {avg_loss:.4f}")
    
    print("\nSaving model...")
    
    lora_state = {name: layer.state_dict() for name, layer in lora_layers.items()}
    torch.save(lora_state, "lora_weights.pt")
    tokenizer.save_pretrained("./model_output")
    
    print("\nTraining completed")
    print(f"LoRA weights saved: lora_weights.pt")
    print(f"Tokenizer saved: ./model_output")
    
    print("\nTest inference...")
    
    model.eval()
    model = model.cpu()
    
    with torch.no_grad():
        prompt = "What is artificial intelligence?"
        inputs = tokenizer(prompt, return_tensors="pt")
        
        outputs = model.generate(
            **inputs,
            max_new_tokens=50,
            temperature=0.7,
            do_sample=True,
            pad_token_id=tokenizer.eos_token_id
        )
        
        generated_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        print(f"\nPrompt: {prompt}")
        print(f"Generated: {generated_text}")


if __name__ == "__main__":
    main()