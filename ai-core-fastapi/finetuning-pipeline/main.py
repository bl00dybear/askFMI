import torch
import torch_xla.core.xla_model as xm
from transformers import AutoModelForCausalLM, AutoTokenizer
from torch.utils.data import DataLoader
import torch_xla.distributed.parallel_loader as pl



from lora_logic import lora_inject
from dataset_text import read_text_dataset,TextDataset
from dataset_qna import read_qa_dataset, InstructionDataset
from train_logic import train
from model_save_logic import save_model,merge_and_save_full_model
from inference_logic import inference_cpu


def main():

    rank=32
    alpha=32
    batch_size=1
    lr=1e-5
    max_seq_len = 4096
    grad_accum_steps = 8
    text_dataset_path="text-data.jsonl"
    qa_dataset_path = "qna-data.json"


    if xm.xla_device_hw(xm.xla_device()) != 'TPU':
        print("[!] TPU device not found. Exiting.")
        return
    else:
        device=xm.xla_device()

    print("\n[STATUS] Pipeline started.\n")

    tokenizer=AutoTokenizer.from_pretrained("mistralai/Mistral-7B-Instruct-v0.1")
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    tokenizer.model_max_length = 8192

    print("\n[STATUS] Tokenizer initialized.\n")


    model=AutoModelForCausalLM.from_pretrained(
        "mistralai/Mistral-7B-Instruct-v0.1",
        torch_dtype=torch.bfloat16,
        device_map=None,
    )

    print("\n[STATUS] Model loaded.\n")

    model.config.use_cache = False

    # reduce activation memnory 
    try:
        model.gradient_checkpointing_enable()
    except Exception:
        pass

    model,lora_layers=lora_inject(model=model,rank=rank,alpha=alpha)

    model=model.to(device)

    ###############################################################################################

    print("\n[STATUS] PHASE 1: Training on text completion dataset")

    sample_texts=read_text_dataset(text_dataset_path)

    print("\n[STATUS] Text processed from file.\n")
    print(f"\n[STATUS] Loaded {len(sample_texts)} samples\n")

    text_dataset=TextDataset(texts=sample_texts,tokenizer=tokenizer,max_len=max_seq_len)
    text_dataloader=DataLoader(
        text_dataset,
        batch_size=batch_size,
        shuffle=True,
        num_workers=0, #neaparat pe TPU
        drop_last=False
    )
    text_dataloader=pl.MpDeviceLoader(loader=text_dataloader,device=device)

    print("\n[STATUS] Dataloader configure\n")

    trainable_params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(trainable_params, lr=lr)

    print("\n[STATUS] Startting training process.\n")

    train(model=model,dataloader=text_dataloader,optimizer=optimizer,device=device,epochs=1,grad_accum_steps=grad_accum_steps)

    ###############################################################################################


    print("\n[STATUS] PHASE 2: Training on Q&A instruction dataset")
    
    qa_data = read_qa_dataset(qa_dataset_path)
    
    print(f"[STATUS] Loaded {len(qa_data)} Q&A samples\n")
    
    qa_dataset = InstructionDataset(data=qa_data, tokenizer=tokenizer,max_len=max_seq_len,min_resp_tokens=16)
    qa_dataloader = DataLoader(
        qa_dataset,
        batch_size=batch_size,
        shuffle=True,
        num_workers=0,
        drop_last=False
    )
    qa_dataloader = pl.MpDeviceLoader(qa_dataloader, device)
    
    print("[STATUS] Starting Q&A training\n")
    train(model=model,dataloader=qa_dataloader,optimizer=optimizer,device=device, epochs=3, grad_accum_steps=grad_accum_steps)
    
    ###############################################################################################

    print("\n[STATUS] Saving model\n")
    save_model(lora_layers=lora_layers, tokenizer=tokenizer)

    print("\n[STATUS] Saving full merged model\n")
    merge_and_save_full_model(model, lora_layers, tokenizer, output_dir="./merged_model")
    
    
    print("\n[STATUS] Inference tests\n")
    inference_cpu(model, tokenizer)
    



if __name__ == "__main__":
    main()