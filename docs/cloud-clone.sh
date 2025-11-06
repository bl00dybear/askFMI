REPO_URL="git@github.com:unibuc-ro/proiect-inginerie-software-rootpwn.git"
FOLDER_LLM="/ai-core-fastapi"
BRANCH_NAME="llm-finetuning" 

ssh-keygen -t ed25519 -C "tpu-vm-key"
cat ~/.ssh/id_ed25519.pub
read -r -p "Am instalat/adăugat cheia SSH în GitHub? Continuați? [y/N]: " response
case "$response" in
    [yY]|[yY][eE][sS]) ;;
    *) echo "Operațiune anulată."; exit 1;;
esac
mkdir llm-finetuning
cd llm-finetung

git init

git remote add origin $REPO_URL

git sparse-checkout init --cone

git sparse-checkout set $FOLDER_LLM

git pull origin $BRANCH_NAME --depth=1

# pip install transformers accelerate peft trl datasets

