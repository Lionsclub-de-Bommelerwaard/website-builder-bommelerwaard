# Lionsclub De Bommelerwaard: nieuwe website

Deze map bevat het complete ontwerp van de nieuwe lionsbommelerwaard.nl, gemaakt in Claude Design.
De opdracht: bouw hiervan een **statische website** (gewone HTML, CSS en een beetje JavaScript) die op elke webhost draait.

## Werkafspraak: Claude Design blijft de bron

- `design/project/` is de bron. Daar staan de ontwerpbestanden zoals ze uit Claude Design komen. **Pas die niet aan.**
- De site bouw je in `site/`. Die map wordt altijd opnieuw opgebouwd vanuit `design/`.
- Teksten, foto's en nieuwe pagina's worden later in Claude Design aangepast. Daarna komt er een nieuwe export, die `design/` en `assets/` vervangt, en draai je de build opnieuw.
- Maak de omzetting daarom **een herhaalbaar script** (bijvoorbeeld `build.py` of `build.mjs`), geen eenmalig handwerk. Na een nieuwe export moet één commando de hele `site/` opnieuw opbouwen.
- Handwerk dat niet uit het ontwerp volgt (gedeelde CSS, formulier-backend, SEO-tags), zet je in `build/` of `static/`, zodat het een nieuwe export overleeft.

## Wat er in de map staat

```
design/
  project/*.dc.html   19 ontwerpbestanden (1 bestand = 1 pagina of studieblad)
  project/canvas.json indeling van het ontwerpcanvas (titels en volgorde)
  asset-map.json      vertaling van /_blob/<id> naar assets/<bestand>
assets/               alle foto's, logo's, de video en de pdf's (235 bestanden)
```
## Architectuur

Javascript zo veel mogelijk in .js files in de /js map
Maak hergebruik mogelijk
Styling via aparte .css files in de /css map
Gebruik dezelfde css class namen zodat aanpassingen direct over de hele site doorgevoerd worden
Zet nieuwsberichten in `static/data/nieuws.json`. `visibleFrom` en `visibleUntil` zijn inclusieve lokale datums/tijden in `YYYY-MM-DD`-formaat, eventueel met `THH:mm`; zonder tijd geldt `00:00`. JavaScript toont een bericht alleen binnen dat venster.

## Het ontwerpformaat (.dc.html)

Elk bestand is één "Design Component" voor de editor van Claude Design. Het lijkt op HTML, maar het is geen kant-en-klare pagina:

- **`<x-dc>…</x-dc>`**: de inhoud van de pagina. Daarbinnen staat de opmaak, grotendeels met inline `style="…"`.
- **`<helmet>…</helmet>`**: hoort in de `<head>`. Hierin staan de Google Fonts-link (Roboto Condensed) en een `<style>`-blok met hover-, focus- en mobiele regels. Dat blok is op elke pagina vrijwel gelijk: haal het naar één gedeeld `site.css`.
- **`{{ naam }}`**: een gat dat gevuld wordt uit `renderVals()` in het script onderaan.
- **`<sc-for list="{{ x }}" as="p">`**: herhaalt een blok voor elk item, bijvoorbeeld foto's in een carrousel.
- **`<sc-if value="{{ x }}">`**: toont een blok alleen als de waarde waar is, bijvoorbeeld het mobiele menu, de lightbox of een bedankmelding.
- **`<script type="text/x-dc" data-dc-script>`**: bevat `class Component extends DCLogic`, met `this.state` en `this.setState()` (in de stijl van React). Hier staan de foto-arrays (`var PHOTOS = [[src, alt, objectPosition], …]`), de menu-logica, tabbladen, filters en formulieren.
- **`<script src="./support.js">`**: de runtime van de editor. Die laat je weg in de statische site.
- **`/_blob/<id>`**: verwijst naar een bestand in `assets/`. Gebruik `design/asset-map.json` voor de vertaling.
- **`href="Main.dc.html#…"`**: interne links. Zet die om naar echte paden (zie hieronder).

**Aanpak:** render de templates in het buildscript naar statische HTML. Vervang daarna de interactiviteit door kleine vanilla-JS-modules: mobiel menu, tabs, carrousel met lightbox, agenda- en nieuwsfilters en formulieren. Zo werkt alles ook zonder framework. Neem gedrag en uiterlijk exact over uit het ontwerp.

## Pagina's

| Ontwerpbestand | Wordt | Opmerking |
|---|---|---|
| Main.dc.html | `/index.html` | Homepage |
| Agenda.dc.html | `/agenda/` | Bevat `.ics`-downloads als data-URL. Maak er echte `.ics`-bestanden van. |
| Nieuws.dc.html | `/nieuws/` | Met filters |
| OverOns.dc.html | `/over-ons/` | |
| Contact.dc.html | `/contact/` | Formulier. De ankers `#onderwerp-…` kiezen vooraf een onderwerp. |
| Privacy.dc.html | `/privacy/` | |
| Activiteit.dc.html | `/koekeloeretoere/` | Formulier en carrousel |
| KoekSponsor.dc.html | `/koekeloeretoere/sponsoring/` | Formulier |
| VreemdGeld.dc.html | `/vreemd-en-oud-geld/` | |
| Jeugd.dc.html | `/jeugduitwisseling/` | |
| Varen.dc.html | `/varen-met-ouderen/` | 24 foto's in de carrousel, "Bekijk alle 105 foto's" in de lightbox, plus een formulier |
| Slag.dc.html | `/slag-om-bommel/` | Pdf-download (scoretabel) |
| Fiets.dc.html | `/fietsenproject/` | |
| Statiegeld.dc.html | `/statiegeldactie/` | Formulier |
| Kachels.dc.html | `/kacheltjes-oekraine/` | Video (mp4, 18 MB) |
| Waal.dc.html | `/waaljutten/` | |
| Sitemap.dc.html, MobielMenu.dc.html, Hover.dc.html | (niet publiceren) | Studiebladen: sitestructuur, het mobiele menu en de hover-stijlen ter referentie |

Bevestig de URL-structuur met Job voordat je publiceert. Bestaande URL's van de huidige site kunnen redirects nodig hebben.

## Huisstijl

- Lions-blauw `#00338D`, Lions-geel `#EBB700`, lichtgeel `#FDF1C7`
- Achtergrond `#E8EDF5`, randen `#D6DDEA`, tekst `#13203F`, grijze tekst `#55565A`
- Koppen in `'Helvetica Neue Condensed', 'Roboto Condensed', 'Arial Narrow'` (700). Broodtekst in `'Helvetica Neue', Helvetica, Arial` (18px, regelhoogte 1,55).
- Knoppen zijn pillen (`border-radius: 999px`) en kaarten hebben 16–24px radius. Gele focusrand: `outline: 3px solid #EBB700`.
- Toegankelijkheid telt mee: de doelgroep is deels ouder. Houd de lettergrootte, de contrasten, klikvlakken van 44px of meer en de `aria`-labels zoals in het ontwerp.

## Nog open voor de livegang

1. **Formulieren** tonen nu alleen een bedankmelding (`setState({ sent: true })`). Kies een verwerker die op een statische host werkt, bijvoorbeeld Formspree, Netlify Forms of een eenvoudige PHP-mailer bij de host, en vraag Job naar het ontvangstadres.
2. **Downloads** (pdf en ics) werkten niet in het ontwerpcanvas. In de statische site moeten ze gewoon werken.
3. **Afbeeldingen**: de foto's zijn maximaal 1600px. Maak er voor het web nog WebP- of AVIF-varianten en `srcset` van, en lazy-load alles onder de vouw.
4. **SEO**: `<title>`, meta-omschrijving, Open Graph-afbeelding, `sitemap.xml`, `robots.txt` en `lang="nl"` per pagina.
5. **Socials**: in het mobiele menu staan de Instagram-, Facebook- en YouTube-links nog op `#`. Neem de echte URL's uit de footer over.
6. **Hosting**: vraag Job waar de site komt te staan.

## Controle

Vergelijk na elke build iedere pagina op 1440px en op 390px breedte met het ontwerp (Playwright-screenshots zijn prima). Klik daarbij menu, tabs, carrousels, lightbox, filters, formulieren en downloads door.

## Build (zo is het opgezet)

- `python3 build.py` bouwt `site/` opnieuw op. Alleen de Python-standaardbibliotheek, plus een JS-engine: Node als die er is, anders JavaScriptCore van macOS.
- `static/js/dc-runtime.js` rendert de `.dc.html`-templates (`{{ }}`, `sc-if`, `sc-for`, `DCLogic`/`setState`). Het buildscript gebruikt die om de HTML vooraf te renderen, en de browser gebruikt hem om dezelfde component interactief te maken. Daardoor werken menu, tabs, filters, carrousel, lightbox en formulieren precies zoals in het ontwerp, zonder handwerk per pagina.
- `build/pages.json`: URL, titel en eventueel `description`/`og_image` per ontwerpbestand. Een nieuw ontwerpbestand verschijnt als waarschuwing bij de build tot het hier is toegevoegd.
- `static/` wordt 1-op-1 naar `site/` gekopieerd. Hier horen `static/js/forms-config.js` (formulier-endpoint), `static/css/extra.css` (eigen CSS) en eventueel `favicon.png` / `robots.txt`.
- De build doet automatisch: `/_blob/`- en `.dc.html`-links omzetten, gedeelde CSS naar `/css/site.css` halen, `.ics`-bestanden maken, social-links in het mobiele menu invullen, `name`-attributen aan formuliervelden geven, lazy-loading, meta- en OG-tags, `sitemap.xml` en `robots.txt`.
- Lokaal bekijken: `python3 -m http.server 8000 --directory site` en open http://localhost:8000.
