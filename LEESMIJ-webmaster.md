# Nieuwe website Lionsclub De Bommelerwaard – overdracht aan de webmaster

Hoi Heimen,

In deze map staat de nieuwe website van lionsbommelerwaard.nl. Job heeft het ontwerp gemaakt in Claude Design. Met Claude Code is daar een statische site van gemaakt: gewone HTML, CSS en een beetje JavaScript, zonder framework en zonder database. Hieronder lees je hoe het in elkaar zit, hoe updates van Job straks verlopen, wat er nog moet gebeuren voor de livegang en welke stappen jij uitvoert.

Er is ook een uitgebreidere technische beschrijving, bedoeld voor Claude Code: [CLAUDE.md](CLAUDE.md).

---

## 1. Wat zit waar

| Map / bestand | Van wie | In git? | Wat |
|---|---|---|---|
| `design/` | Job (export uit Claude Design) | ja | De ontwerpbestanden (`*.dc.html`). **Niet met de hand aanpassen**: bij een nieuwe export wordt deze map vervangen. |
| `assets/` | Job (export) | ja | Foto's, logo's, de video (18 MB) en de pdf's. Ongeveer 76 MB. |
| `build.py` | Claude Code | ja | Het buildscript: zet `design/` + `assets/` om naar `site/`. |
| `build/pages.json` | Claude Code | ja | Per pagina de URL, de titel en eventueel een omschrijving of OG-afbeelding. |
| `static/` | Claude Code | ja | JavaScript (`dc-runtime.js`, formulieren) en plek voor eigen CSS, favicon en dergelijke. Wordt 1-op-1 naar `site/` gekopieerd. |
| `static/data/nieuws.json` | Webmaster | ja | Nieuwsberichten met inclusieve `visibleFrom`- en `visibleUntil`-datums/tijden (`YYYY-MM-DD` of `YYYY-MM-DDTHH:mm`). |
| `.agents/skills/` | Project | ja | Zes projectskills voor AI-codeassistenten: `grill-me`, `implement`, `tdd`, `diagnosing-bugs`, `code-review` en `codebase-design`. |
| `skills-lock.json` | Skills CLI | ja | Vergrendelt de herkomst en versie van de projectskills. |
| `update-export.sh` | Claude Code | ja | Verwerkt een nieuwe export van Job in één keer. |
| `.github/workflows/build.yml` | Claude Code | ja | GitHub Actions: bouwt en publiceert de site bij elke push. |
| `site/` | gegenereerd | **nee** | De uiteindelijke website. Wordt bij elke build gewist en opnieuw gemaakt. |
| `../Ontvangen van Job/`, `*.zip` | Job | **nee** | Originele zips; die staan naast deze map op Google Drive. |

### Hoe de build werkt

```bash
python3 build.py
```

- Je hebt alleen Python 3 nodig (standaardbibliotheek) en een JavaScript-engine. Het script gebruikt **Node.js** als dat geïnstalleerd is, en anders de JavaScriptCore-engine die op macOS standaard aanwezig is.
- `static/js/dc-runtime.js` leest het templateformaat van Claude Design (`{{ }}`, `<sc-if>`, `<sc-for>`, `class Component extends DCLogic` met `setState`). De build gebruikt die runtime om elke pagina vooraf naar HTML te renderen, zodat zoekmachines en bezoekers zonder JavaScript alles zien. In de browser gebruikt dezelfde runtime de pagina's om menu, filters, tabs, carrousels, de lightbox en formulieren te laten werken, precies zoals in het ontwerp.
- De build doet ook automatisch: links omzetten naar nette URL's (`/agenda/` enzovoort), gedeelde CSS in `/css/site.css` zetten, `.ics`-agendabestanden maken, de social-links invullen, `name`-attributen aan formuliervelden geven, lazy-loading, meta- en OG-tags, `sitemap.xml` en `robots.txt`.
- De nieuwsberichten staan in `static/data/nieuws.json`. Pas daar de tekst, afbeelding, link en zichtbaarheid aan; `visibleFrom` en `visibleUntil` zijn inclusieve lokale datums/tijden in `YYYY-MM-DD`-formaat, eventueel met `THH:mm`. Zonder tijd geldt `00:00`. De build neemt alleen nu zichtbare berichten in de vooraf gerenderde HTML op en de browser leest hetzelfde JSON-bestand opnieuw in.
- De projectskills in `.agents/skills/` zijn meegecommit en beschikbaar voor andere developers die de repository openen met een compatibele AI-codeassistent.
- Staat er in een nieuwe export een **nieuwe pagina**, dan meldt de build dat met een waarschuwing. Voeg die pagina dan toe aan `build/pages.json` met een URL en titel.

Lokaal bekijken:

```bash
python3 -m http.server 8000 --directory site
```

Open daarna http://localhost:8000.

> **Let op:** de build is tot nu toe alleen op een Mac getest, met de JavaScriptCore-engine. Met Node.js (op GitHub en op Windows of Linux) zou het ook moeten werken, maar dat is nog niet geprobeerd. Draai de build daarom één keer met Node voordat je erop vertrouwt.

---

## 2. Afgesproken werkwijze voor updates

**Google Drive is alleen de plek waar Job zijn export neerzet. De repository op GitHub is de bron van de site.**

```
Job                     Google Drive                  Heimen                       GitHub
Claude Design  ──zip──▶ Lions website/Exports/  ──▶  ./update-export.sh zip  ──▶  push → Actions bouwt
                                                       controleren, commit          en publiceert
```

1. **Job** past teksten, foto's of pagina's aan in Claude Design. Daarna vraagt hij om een export voor Claude Code en zet de zip in de gedeelde map **`Lions website/Exports/`** op Google Drive. Geef de zip bij voorkeur de datum in de naam.
2. **Jij** voert in je lokale clone van de repository uit:
   ```bash
   ./update-export.sh "pad/naar/Google Drive/Lions website/Exports/export-2027-01-15.zip"
   ```
   Het script vervangt alleen `design/` en `assets/`, draait de build en laat zien wat er veranderd is. Controleer de site lokaal en commit en push daarna:
   ```bash
   git add design assets
   git commit -m "Nieuwe export van Claude Design"
   git push
   ```
3. **GitHub Actions** bouwt de site en zet hem live.

### Waarom de repository niet in Google Drive staat
- Een wijziging op Google Drive start geen build op GitHub. Iemand of iets moet de export van Drive naar GitHub brengen.
- Een git-repository in een map die Google Drive synchroniseert geeft problemen, zoals conflictkopieën en een beschadigde `.git`-map. Clone de repository daarom op je eigen computer, buiten Google Drive.

### Alternatieven, als jij niet bij elke update betrokken wilt zijn
- **Job uploadt zelf naar GitHub.** Hij vervangt `design/` en `assets/` via de GitHub-website of GitHub Desktop. Daarna bouwt Actions de site vanzelf. Dat vraagt een korte uitleg aan Job. Nadeel: niemand controleert de site meer voordat hij live gaat.
- **Volledig automatisch vanaf Google Drive.** Een geplande GitHub Action (bijvoorbeeld elk uur of elke nacht) haalt met `rclone` en een Google-serviceaccount de nieuwste zip uit `Exports/`, voert `update-export.sh` uit en commit. Dat kan, maar het vraagt een koppeling met Google Drive die je moet onderhouden, en het is kwetsbaarder. Overweeg dit pas als de handmatige route goed loopt.

---

## 3. Eerste keer opzetten (jouw stappen)

1. Maak een repository aan op GitHub, bijvoorbeeld `lions-bommelerwaard-site`.
2. Kopieer de inhoud van deze map naar een lokale map **buiten** Google Drive. De `.gitignore` houdt `site/`, de zips en `Ontvangen van Job/` vanzelf buiten git. Doe daarna:
   ```bash
   git init -b main
   git add .
   git commit -m "Eerste versie nieuwe website"
   git remote add origin git@github.com:<organisatie>/lions-bommelerwaard-site.git
   git push -u origin main
   ```
3. Test de build met Node.js: `node --version`, daarna `python3 build.py`, en controleer `site/`.
4. Kies de hosting (zie hieronder) en zet de deploy-stap goed.
5. Maak op Google Drive de map `Lions website/Exports/` aan en spreek met Job af dat nieuwe exports daar komen.

### Hosting
De workflow in `.github/workflows/build.yml` publiceert standaard op **GitHub Pages**. Let daarbij op:
- De site gebruikt absolute paden (`/agenda/`, `/assets/…`). Daarom moet hij op de **root van een domein** staan: een eigen domein (`www.lionsbommelerwaard.nl`) of een `<naam>.github.io`-repository. Onder `gebruiker.github.io/repo-naam/` werken de links niet.
- Voor een eigen domein zet je een bestand `static/CNAME` met daarin `www.lionsbommelerwaard.nl`, en je stelt de DNS in volgens de documentatie van GitHub Pages.
- Blijft de site bij de huidige provider? Vervang dan de `deploy`-job door een FTP- of SFTP-upload van `site/`, bijvoorbeeld met `SamKirkland/FTP-Deploy-Action` en de inloggegevens als GitHub-secrets.
- `site_url` in `build/pages.json` moet overeenkomen met het uiteindelijke domein. Die wordt gebruikt voor canonical-URL's, OG-tags en `sitemap.xml`.

---

## 4. Nog open voor de livegang

1. **Formulieren**: die tonen nu alleen de bedankmelding uit het ontwerp en versturen nog niets. Alle velden hebben al een `name`. Kies een verwerker die werkt met een statische host, zoals Formspree, Netlify Forms of een PHP-mailer bij de host. Vul daarna `endpoint` in [static/js/forms-config.js](static/js/forms-config.js) in. Vraag Job naar het ontvangstadres. `static/js/forms.js` stuurt de velden met `fetch` (POST, FormData) naar dat adres en toont pas bij succes de bedankmelding.
2. **Afbeeldingen**: de foto's zijn tot 1600px breed en de site is ongeveer 81 MB. WebP- of AVIF-varianten met `srcset` moeten nog gemaakt worden. Bij voorkeur doe je dat als stap in `build.py`, zodat het ook na een nieuwe export gebeurt. Lazy-loading werkt al.
3. **URL-structuur en redirects**: bevestig de URL's (in `build/pages.json`) met Job. Zet 301-redirects van de URL's van de huidige site naar de nieuwe.
4. **Favicon**: zet een `static/favicon.png`. De build voegt hem dan automatisch toe.
5. **404-pagina**: die is er nog niet.
6. **Lightbox**: er is nog geen bediening met het toetsenbord (Esc en pijltjes), want die zit ook niet in het ontwerp. Dit is wenselijk voor de toegankelijkheid.
7. **Controle**: vergelijk na een build elke pagina op 1440px en 390px breedte met het ontwerp. Klik menu, tabs, carrousels, lightbox, filters, formulieren en downloads door.

---

## 5. Belangrijke afspraken

- **Pas `design/` en `assets/` nooit met de hand aan.** Bij de volgende export van Job gaan die wijzigingen verloren. Inhoudelijke wijzigingen lopen altijd via Job en Claude Design.
- Technisch handwerk (eigen CSS, scripts, SEO, formulieren) zet je in `static/`, `build/` of `build.py`. Daar blijft het bewaard bij een nieuwe export.
- `site/` komt nooit in git. Die wordt altijd opnieuw gebouwd.
