import torch
import torch.nn as nn
import torch_xla as xla
import torch_xla.core.xla_model as xm
import torch_xla.distributed.parallel_loader as pl
from transformers import AutoModelForCausalLM, AutoTokenizer
from torch.utils.data import Dataset, DataLoader
import json
import gc


class LoRALayer(nn.Module):
    def __init__(self, in_feat,out_feat,rank=8,alpha=16,dtype=torch.bfloat16):
        super().__init__()

        self.rank=rank
        self.alpha=alpha
        self.scaling=alpha/rank
        self.dtype=dtype

        self.A=nn.Parameter(torch.zeros(in_feat,rank,dtype=dtype))
        self.B=nn.Parameter(torch.zeros(rank,out_feat,dtype=dtype))

        # W ~ N(0, sqrt(2/n)) - distributia kaiming
        # W ~ U(-bound, bound) unde bound = sqrt(6 / ((1 + a²) * fan_in)) - distributia uniforma kaiming
        # fan_in e nr de inputuri al layerului  Q
        # dezvoltata pentru a evita gradient vanishing si gradient exploding, optimizata pentu ReLU

        nn.init.kaiming_uniform_(tensor=self.A,mode='fan_in',a=5**0.5)
        nn.init.zeros_(self.B)

    # forwardul cu lora functioneaza asa: y = Wx + α/r*B(Ax) (vezi /doc/LoRA.pdf)
    def forward(self, orig_output,tensor):
        tensor=tensor.to(self.dtype)
        # tensor shape: (batch, seq_len, in_feat) or (batch*seq_len, in_feat)
        # A shape: (in_feat, rank)
        # B shape: (rank, out_feat)
        lora_out = (tensor @ self.A) @ self.B * self.scaling
        return orig_output+lora_out



# Ce se întâmplă în forward pass:

# 1. Input la model (ce primește modelul):
# model_input = input_ids[:-1]  # Toate token-urile EXCEPT ultimul
# [150, 2341, 15678, 234, 8901]
# Când  sunt  admi   la   FMI

# 2. Predicții (ce generează modelul):
# predictions = model(model_input)
# Shape: (5, vocab_size) - 5 predicții, una pentru fiecare poziție

# 3. Target (ce ar trebui să prezică):
# targets = labels[1:]  # Toate token-urile EXCEPT primul
# [2341, 15678, 234, 8901, 2]
# sunt  admi   la   FMI   ?

# 4. Comparație (loss calculation):
# Poziție 0: input="Când"       → predict="sunt"      vs target="sunt"      ✓
# Poziție 1: input="sunt"       → predict="admiterile" vs target="admiterile" ✓
# Poziție 2: input="admiterile" → predict="la"        vs target="la"        ✓
# Poziție 3: input="la"         → predict="FMI"       vs target="FMI"       ✓
# Poziție 4: input="FMI"        → predict="?"         vs target="?"         ✓

class TextDataset(Dataset):
    def __init__(self,texts,tokenizer,max_len=512):
        self.tokenizer=tokenizer
        self.max_len=max_len
        self.texts=texts

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, idx):
        text = self.texts[idx]

        encoded = self.tokenizer(
            text,
            truncation=True,
            max_length=self.max_len,
            padding="max_length",
            return_tensors="pt"
        )

        #(1, 512) → (512,)
        input_ids = encoded["input_ids"].squeeze(0)
        attention_mask = encoded["attention_mask"].squeeze(0)

        labels = input_ids.clone()
        # INPUT:  "Când sunt admiterile la FMI ?"
        # TARGET: "sunt admiterile la FMI ? [EOS]"
        # (modelul învață să prezică următorul token)

        labels[attention_mask == 0] = -100
        # Setăm -100 pentru tokenii de padding
        # PyTorch CrossEntropyLoss IGNORĂ automat label-urile cu valoarea -100
        # Astfel modelul nu învață din padding!

        # input_ids:      [150, 2341, 15678, ..., 0,    0,    0   ]
        # attention_mask: [1,   1,    1,     ..., 0,    0,    0   ]
        # labels:         [150, 2341, 15678, ..., -100, -100, -100]
        #                  ↑    ↑     ↑           ↑     ↑     ↑

        return {
            "input_ids": input_ids,
            "attention_mask": attention_mask,
            "labels": labels
        }

# Format
# [
#     {
#         "messages": [
#             {"role": "user", "content": "Când sunt admiterile?"},
#             {"role": "assistant", "content": "Admiterile sunt în iulie."}
#         ]
#     },
#     ...
# ]
class InstructionDataset(Dataset):
    def __init__(self, data, tokenizer, max_len):
        self.data = data
        self.tokenizer = tokenizer
        self.max_len = max_len

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        item = self.data[idx]
        messages = item["messages"]

        user_msg = messages[0]["content"]
        assistant_msg = messages[1]["content"]

        # Format: [INST] user message [/INST] assistant message
        prompt = f"[INST] {user_msg} [/INST]"
        response = f" {assistant_msg}"
        full_text = prompt + response

        prompt_encoded = self.tokenizer(
            prompt,
            add_special_tokens=True,
            truncation=False,
            return_tensors="pt"
        )
        prompt_len = prompt_encoded["input_ids"].shape[1]

        full_encoded = self.tokenizer(
            full_text,
            truncation=True,
            max_length=self.max_len,
            padding="max_length",
            return_tensors="pt"
        )

        # (1, max_len) → (max_len,)
        input_ids = full_encoded["input_ids"].squeeze(0)
        attention_mask = full_encoded["attention_mask"].squeeze(0)

        labels = input_ids.clone()

        labels[:prompt_len] = -100  # Ignoră prompt-ul
        labels[attention_mask == 0] = -100  # Ignoră padding-ul

        # Exemplu:
        # input_ids: [INST, Când, sunt, adm, ?, /INST, Adm, sunt, în, iul, ., 0, 0]
        # labels:    [-100, -100, -100, -100, -100, -100, Adm, sunt, în, iul, ., -100, -100]
        #             └────── ignoră prompt ──────┘       └─ învață ─┘  └─ ignoră pad ─┘

        return {
            "input_ids": input_ids,
            "attention_mask": attention_mask,
            "labels": labels
        }



def lora_inject(model,rank,alpha):
    dtype=next(model.parameters()).dtype

    # loop care da freeze la parametrii originali ai modelului, deoarece nu vrem sa fie antrenati
    for param in model.parameters():
        param.requires_grad = False

    # vezi /doc/mistral7b.md pentru a vedea unde sunt modulele astea, si pe ele adaugam lora deoarece
    # astea sunt layerele care invata. prioritar sunt modulele din self attention si daca ne permit resursele
    # adaugam lora si pe MLP (se poate si fara MLP pentru eficienta computationala, dar e trade-off pe performanta)
    layer_modules=["q_proj","v_proj","k_proj","o_proj","gate_proj","up_proj","down_proj"]
    lora_layers={}
    layer_index=0

    # /doc/mistral7b.md <-- acolo ai structura modelului, necesara pt a intelege parcurgerea asta de layere si module
    # lora_layers exista deoarece vrem sa salvam weight urile de dupa antrenament si ele se salveaza dictionar
    for layer in model.model.layers:
        for layer_module in layer_modules:
            if hasattr(layer.self_attn,layer_module):
                module=getattr(layer.self_attn,layer_module)

                if isinstance(module,nn.Linear):
                    in_feat=module.in_features
                    out_feat=module.out_features

                    lora_layer=LoRALayer(in_feat=in_feat,out_feat=out_feat,rank=rank,alpha=alpha,dtype=dtype)
                    layer_name=f"lora_layer_{layer_index}_{layer_module}"
                    setattr(model, layer_name,lora_layer)
                    lora_layers[layer_name]=lora_layer

                    # module.forward=lambda tensor,orig=module.forward,lora=lora_layer:lora(orig(tensor),tensor)
                    def make_forward(orig_forward, lora_layer):
                        def new_forward(x):
                            orig_out = orig_forward(x)
                            return lora_layer(orig_out, x)
                        return new_forward

                    module.forward = make_forward(module.forward, lora_layer)

        layer_index+=1

    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    total = sum(p.numel() for p in model.parameters())
    print(f"\nLoRA injected: {len(lora_layers)} adapters")
    print(f"Trainable: {trainable:,} / {total:,} ({100*trainable/total:.2f}%)")

    return model, lora_layers


def read_text_dataset(text_dataset_path,max_samples):
    sample_texts = []
    with open(text_dataset_path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            if i >= max_samples:
                break
            data = json.loads(line)
            sample_texts.append(data["text"])

    print(f"Loaded {len(sample_texts)} examples")


def train(model, dataloader, optimizer, device, grad_accum_steps=4, epochs=3):
    model.train()

    for epoch in range(epochs):
        print(f"\n{'='*60}")
        print(f"Epoch {epoch + 1}/{epochs}")
        print(f"{'='*60}")

        epoch_loss = 0
        optimizer.zero_grad()

        total_batches = len(dataloader)

        for step, batch in enumerate(dataloader):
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
                # xla.sync()
                xm.mark_step()

            epoch_loss += loss.item() * grad_accum_steps

            if (step + 1) % 100 == 0:
                avg_loss = epoch_loss / (step + 1)
                print(f"Step [{step + 1}/{total_batches}] - Loss: {loss.item() * grad_accum_steps:.4f} - Avg Loss: {avg_loss:.4f}")

        avg_epoch_loss = epoch_loss / total_batches
        print(f"\nEpoch {epoch + 1} completed - Average Loss: {avg_epoch_loss:.4f}")

    return avg_epoch_loss


def save_model(lora_layers,tokenizer):
    lora_state = {name: layer.state_dict() for name, layer in lora_layers.items()}
    torch.save(lora_state, "lora_weights.pt")
    tokenizer.save_pretrained("./model_output")


def inference(model,tokenizer):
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

def main():

    rank=32
    alpha=64
    batch_size=4
    lr=5e-5
    text_dataset_path="training_data.jsonl"


    if xm.xla_device_hw(xm.xla_device()) != 'TPU':
        print("[!] TPU device not found. Exiting.")
        return
    else:
        device=xm.xla_device()

    print("\n[STATUS] Pipeline started.\n")

    tokenizer=AutoTokenizer.from_pretrained("mistralai/Mistral-7B-Instruct-v0.1")
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"

    print("\n[STATUS] Tokenizer initialized.\n")


    model=AutoModelForCausalLM.from_pretrained(
        "mistralai/Mistral-7B-Instruct-v0.1",
        torch_dtype=torch.bfloat16,
        device_map=None,
    )

    print("\n[STATUS] Model loaded.\n")

    model.config.use_cache = False

    model,lora_layers=lora_inject(model=model,rank=rank,alpha=alpha)

    model=model.to(device)


    with open(text_dataset_path, "r", encoding="utf-8") as f:
        sample_texts = [json.loads(line)["text"] for line in f]

    print("\n[STATUS] Text processed from file.\n")

    text_dataset=TextDataset(texts=sample_texts,tokenizer=tokenizer)
    text_dataloader=DataLoader(
        dataset=text_dataset,
        batch_size=batch_size,
        shuffle=True,
        num_workers=0 #neaparat pe TPU
    )
    text_dataloader=pl.MpDeviceLoader(loader=text_dataloader,device=device)

    print("\n[STATUS] Dataloader configure\n")

    trainable_params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(trainable_params, lr=lr)

    print("\n[STATUS] Startting training process.\n")

    train(model=model,dataloader=text_dataloader,optimizer=optimizer,device=device,epochs=2)

    save_model(lora_layers=lora_layers,tokenizer=tokenizer)

    print("\n[STATUS] Inference\n")

    inference(model,tokenizer)





if __name__ == "__main__":
    main()