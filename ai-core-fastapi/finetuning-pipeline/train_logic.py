import torch
import torch_xla.core.xla_model as xm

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


def train(model, dataloader, optimizer, device, grad_accum_steps=4, epochs=3, max_grad_norm=1.0):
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
                # total_norm = (∑ ||g_i||_2^2)^(1/2); dacă total_norm > max_grad_norm, înmulțește fiecare g_i cu clip_coef = max_grad_norm / (total_norm + ε);
                # stabilizează antrenarea, limitează pașii mari ai optimizatorului fără a altera direcția gradientului (un downscaling al gradientilor)
                torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad],max_grad_norm)
                
                xm.optimizer_step(optimizer)
                optimizer.zero_grad()
                xm.mark_step()

            epoch_loss += loss.item() * grad_accum_steps

            if (step + 1) % 100 == 0:
                avg_loss = epoch_loss / (step + 1)
                print(f"Step [{step + 1}/{total_batches}] - Loss: {loss.item() * grad_accum_steps:.4f} - Avg Loss: {avg_loss:.4f}")

        avg_epoch_loss = epoch_loss / total_batches
        print(f"\nEpoch {epoch + 1} completed - Average Loss: {avg_epoch_loss:.4f}")

    return avg_epoch_loss