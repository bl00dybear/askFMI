from rag_pipeline import query_rag, init_rag


def main():
    retriever,pipe = init_rag()

    print(query_rag("Care este programul de la secretariat ?", retriever, pipe))


if __name__ == "__main__":
    main()