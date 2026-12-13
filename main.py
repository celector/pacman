"""Point d'entrée web (pygbag) et desktop pour Eaterman."""

import asyncio

from game.app import main

asyncio.run(main())
