"""Point d'entrée web (pygbag) et desktop pour Eaterman."""

import asyncio

import pygame


async def boot():
    # Sur wasm, Pygame arrive par étapes : attendre pygame.init
    for _ in range(400):
        if hasattr(pygame, "init"):
            break
        await asyncio.sleep(0.05)

    from game.constants import ensure_pygame

    ensure_pygame()

    from game.app import main

    await main()


asyncio.run(boot())
