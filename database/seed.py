from faker import Faker
from .async_config import AsyncSessionLocal
import asyncio
from sqlalchemy import select
from .models import Tag, Category, Product

fake = Faker()

# seed 100 tag 
async def seed_tags(session):

    check = await session.execute(select(Tag))
    tags = check.scalars().all()
    if tags:
        print("Tags already seeded.")
        return tags

    tags = []
    for _ in range(100):
        # unique 
        tag = Tag(name=fake.unique.word())
        session.add(tag)
        tags.append(tag)
    await session.commit()
    return tags

# seed 100 category
async def seed_categories(session):
    check = await session.execute(select(Category))
    categories = check.scalars().all()
    if categories:
        print("Categories already seeded.")
        return categories

    categories = []
    for _ in range(100):
        category = Category(name=fake.unique.word())
        session.add(category)
        categories.append(category)
    await session.commit()
    return categories


# seed 10000 products
async def seed_products(session, categories, tags):
    check = await session.execute(select(Product))
    products = check.scalars().all()
    if products:
        print("Products already seeded.")
        return products

    try:
        products = []
        for _ in range(10000):
            product = Product(
                name=fake.sentence(nb_words=3),
                slug=fake.unique.slug(),
                description=fake.sentence(),
                price=round(fake.pydecimal(left_digits=3, right_digits=2, positive=True), 2),
                category_id=fake.random_element(categories).id,
                stock=fake.random_int(min=0, max=100)
            )
            # Assign random tags to the product
            product.tags = fake.random_elements(elements=tags, length=fake.random_int(min=1, max=5), unique=True)
            session.add(product)
            products.append(product)
        await session.commit()
        return products
    except Exception as e:
        print(f"Error seeding products: {e}")
        await session.rollback()
        return []


async def seed_database():
    async with AsyncSessionLocal() as session:
        tags = await seed_tags(session)
        if tags:
            print(f"Seeded {len(tags)} tags.")
        categories = await seed_categories(session)
        if tags and categories:
            print(f"Seeded {len(categories)} categories.")
            products = await seed_products(session, categories, tags)
            if products:
                print(f"Seeded {len(products)} products.")
        print("Database seeding completed.")


if __name__ == "__main__":
    asyncio.run(seed_database())