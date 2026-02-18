import asyncio
import logging
from providers.openrouter_embeddings import OpenRouterEmbeddings

logging.basicConfig(level=logging.INFO)

async def main():
    print("Attempting to instantiate OpenRouterEmbeddings...")
    try:
        embeddings = OpenRouterEmbeddings(
            api_key="sk-test",
            model_name="openai/text-embedding-3-small",
            dimensions=1024
        )
        print("Success!")
        print(f"Dimension: {embeddings.dimension}")
        print(f"Provider: {embeddings.provider_name}")
    except TypeError as e:
        print(f"Caught TypeError: {e}")
    except Exception as e:
        print(f"Caught Exception: {e}")

if __name__ == "__main__":
    asyncio.run(main())
