import torch
import json
from torch.utils.data import Dataset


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
    def __init__(self, data, tokenizer, max_len=512):
        self.data = data
        self.tokenizer = tokenizer
        self.max_len = max_len

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        item = self.data[idx]
        msgs = item.get("messages", [])

        last_assistant_idx = None
        for i, m in enumerate(msgs):
            if m.get("role") == "assistant":
                last_assistant_idx = i

        if last_assistant_idx is None:
            prompt_text = "[INST] Întrebare [/INST]"
            response_text = " Răspuns"
        else:
            context_msgs = msgs[:last_assistant_idx]
            target_msg = msgs[last_assistant_idx]["content"]
            prompt_parts = []
            i = 0
            while i < len(context_msgs):
                m = context_msgs[i]
                if m["role"] == "user":
                    user_content = m["content"]
                    assistant_follow = ""
                    if i + 1 < len(context_msgs) and context_msgs[i + 1]["role"] == "assistant":
                        assistant_follow = " " + context_msgs[i + 1]["content"]
                        i += 1
                    prompt_parts.append(f"[INST] {user_content} [/INST]{assistant_follow}")
                elif m["role"] == "assistant":
                    prompt_parts.append(m["content"])
                i += 1
            prompt_text = "".join(prompt_parts) if prompt_parts else "[INST] Întrebare [/INST]"
            response_text = " " + target_msg

        prompt_ids = self.tokenizer(prompt_text, add_special_tokens=False)["input_ids"]
        resp_ids = self.tokenizer(response_text if response_text.strip() else " [OK]", add_special_tokens=False)["input_ids"]

        max_prompt_len = max(1, self.max_len - self.min_resp_tokens)
        if len(prompt_ids) > max_prompt_len:
            prompt_ids = prompt_ids[:max_prompt_len]

        input_ids = (prompt_ids + resp_ids)[:self.max_len]
        attention_mask = [1] * len(input_ids)
        pad_len = self.max_len - len(input_ids)
        if pad_len > 0:
            pad_id = self.tokenizer.pad_token_id
            input_ids += [pad_id] * pad_len
            attention_mask += [0] * pad_len

        input_ids_tensor = torch.tensor(input_ids, dtype=torch.long)
        attention_mask_tensor = torch.tensor(attention_mask, dtype=torch.long)

        labels = input_ids_tensor.clone()
        prompt_len = min(len(prompt_ids), self.max_len)
        labels[:prompt_len] = -100
        labels[attention_mask_tensor == 0] = -100

        if (labels != -100).sum().item() == 0:
            # inject fallback token(s)
            fb = self.tokenizer(" [OK]", add_special_tokens=False)["input_ids"]
            pos = prompt_len
            for t in fb:
                if pos >= self.max_len: break
                input_ids_tensor[pos] = t
                attention_mask_tensor[pos] = 1
                labels[pos] = t
                pos += 1

        # Exemplu:
        # input_ids: [INST, Când, sunt, adm, ?, /INST, Adm, sunt, în, iul, ., 0, 0]
        # labels:    [-100, -100, -100, -100, -100, -100, Adm, sunt, în, iul, ., -100, -100]
        #             └────── ignoră prompt ──────┘       └─ învață ─┘  └─ ignoră pad ─┘

        return {
            "input_ids": input_ids_tensor,
            "attention_mask": attention_mask_tensor,
            "labels": labels
        }


def read_qa_dataset(qa_dataset_path, max_samples=None, filter_empty=True):
    with open(qa_dataset_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if filter_empty:
        filtered = []
        for obj in data:
            msgs = obj.get("messages", [])
            if len(msgs) == 0:
                continue
            has_user = any(m.get("role") == "user" for m in msgs)
            has_assistant = any(m.get("role") == "assistant" for m in msgs)
            if has_user and has_assistant:
                filtered.append(obj)
        data = filtered
    if max_samples:
        data = data[:max_samples]
    print(f"Loaded {len(data)} Q&A examples (after filtering)")
    return data