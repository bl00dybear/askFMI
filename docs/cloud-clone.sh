REPO_URL="git@github.com:unibuc-ro/proiect-inginerie-software-rootpwn.git"
FOLDER_LLM="/ai-core-fastapi"
BRANCH_NAME="llm-finetuning" 

mkdir llm-finetuning
cd llm-finetung

git init

git remote add origin $REPO_URL

git sparse-checkout init --cone

git sparse-checkout set $FOLDER_LLM

git pull origin $BRANCH_NAME --depth=1
