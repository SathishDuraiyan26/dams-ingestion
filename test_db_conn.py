import asyncio
import asyncpg
import sys

async def test_db():
    try:
        conn = await asyncpg.connect("postgresql://postgres:satz%402606@localhost:5432/smartdocs")
        print("Connection successful!")
        await conn.close()
        sys.exit(0)
    except Exception as e:
        print(f"Connection failed: {e}")
        sys.exit(1)

if __name__ == '__main__':
    asyncio.run(test_db())
