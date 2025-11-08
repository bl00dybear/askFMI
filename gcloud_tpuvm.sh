#!/bin/bash


gcloud alpha compute tpus tpu-vm create tpuvmv6e \
  --zone=europe-west4-a \
  --accelerator-type=v6e-8 \
  --version=v2-alpha-tpuv6e \
  --project=rag-finetunning \
  --spot

gcloud alpha compute tpus tpu-vm ssh tpuvmv6e --zone=europe-west4-a