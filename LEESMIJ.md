# Lions Bommelerwaard: export voor Claude Code

Export van het canvas "Lions Bommelerwaard – nieuwe site" uit Claude Design, 21 november 2026.

## Zo begin je

1. Pak deze zip uit in een map, bijvoorbeeld `lions-site`.
2. Open een terminal in die map en start `claude`.
3. Geef als eerste opdracht:
   > Lees CLAUDE.md en bouw de statische site met een herhaalbaar buildscript.

Claude Code leest `CLAUDE.md` vanzelf. Daarin staan het ontwerpformaat, de paginalijst, de huisstijl en wat er voor de livegang nog geregeld moet worden.

## Later bijwerken vanuit Claude Design

1. Pas teksten en foto's aan in Claude Design.
2. Vraag daar om een nieuwe export voor Claude Code.
3. Vervang de mappen `design/` en `assets/` door de nieuwe versie.
4. Laat Claude Code de build opnieuw draaien.

## Inhoud

- `design/project/`: de 19 ontwerpbestanden en de canvasindeling
- `design/asset-map.json`: welke foto bij welke verwijzing hoort
- `assets/`: alle 235 foto's, logo's, de video en de pdf's
- `CLAUDE.md`: de werkinstructie voor Claude Code
