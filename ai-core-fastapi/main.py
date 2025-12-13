from rag_pipeline import query_rag, init_rag


def main():
    init_rag(index_if_empty=False)

    print(query_rag("Care sunt condițiile de admitere la FMI?"))


if __name__ == "__main__":
    main()