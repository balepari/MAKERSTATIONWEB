# Rifacimento sito Maker Station: piano

Stato al 15/12/2026.

## 1. Cosa c'è nel vecchio sito

- **Sito**: www.makerstation.it, CMS "GPT" in ASP classico scritto da 3pix Studio. È ancora online su un server Windows a parte (89.31.72.170), non su Ionos.
- **Contenuti pubblici**: 7 pagine (Chi siamo, Lo statuto, Le nostre attività, Workshop, Progetti, FabLab Junior, Contatti) e **56 articoli** del blog (2014–2025), con **162 immagini**.
- **Nessun contenuto mancante**. Il confronto col database (`birokestudio_it_makerstation.sql`, 15/12/2026) dà 58 articoli:
  - i 56 pubblicati coincidono con quelli estratti dal sito live;
  - 2 sono bozze nascoste, già sostituite da articoli pubblicati, e non vanno migrate:
    - n. 85 "TIME LAPSE": una sola riga, sostituito da "TIME LAPSE Nuova Versione";
    - n. 123 "Ritornano i laboratori autunno/inverno": testo segnaposto, sostituito dal n. 124.
- Le cartelle `public/argomenti/12, 13, 14, 15, 60, 69, 85, 123` sono **vuote**: sono resti di articoli cancellati o articoli senza immagini.
- 2 pagine nascoste ("Laboratorio di Programmazione con Scratch e Lego WeDo" e "Nuovo") sono vuote.
- Il DB contiene anche le **categorie originali** ("temi"): Maker Station, Elettronica, Stampa 3D, Idee innovative, FabLab Junior, Eventi e date. Sono assegnate però solo a 36 articoli su 56, per cui nell'export si usano le categorie dedotte per parole chiave.

### I due dump SQL
- `birokestudio_it_biroke.sql` è il database di **Biroke Studio**, non di Maker Station: fatture, clienti, IBAN, password. Non serve alla migrazione.
- `birokestudio_it_makerstation.sql` è il database corretto del sito. Contiene dati personali: utenti, messaggi arrivati dal modulo contatti, iscritti alla newsletter.

I contenuti sono stati estratti **dal sito live**; il database è servito per la verifica.

### ⚠️ Sicurezza
- In `legacy/css/` ci sono **3 webshell** (backdoor): `2380NQtU.php`, `ADsD11.aspx`, `p3ovFx2.asp`. Il vecchio server è stato compromesso. Non vanno riusate e conviene avvisare chi gestisce il server.
- `configurazione/gpt_configurazione.xml` contiene in chiaro le password del database e dell'SMTP: vanno considerate compromesse.
- Entrambi i dump contengono dati personali (quello di Biroke anche dati fiscali di terzi). Per questo `legacy/` è escluso dal git (`.gitignore`) e non va condiviso.

## 2. Migrazione dei contenuti (automatica)

```
python -I tools/crawl_makerstation.py work/crawl legacy     # scarica ed estrae (con cache)
python -I tools/build_export.py work/crawl/content.json legacy export
```

Output in `export/`:

| File | A cosa serve |
|---|---|
| `makerstation-wordpress.xml` | **Import automatico** da WordPress (Strumenti → Importa → WordPress, spuntando "Scarica e importa file allegati"). Contiene pagine, articoli con la data originale, categorie proposte, immagine in evidenza e galleria. |
| `consultazione.html` | Da aprire nel browser per leggere tutto e **copiare** titolo, HTML o testo formattato con un clic (per il lavoro a mano). |
| `media/<slug>/` | Immagini originali raggruppate per articolo. |
| `redirect.csv` | Vecchi URL → nuovi URL, da importare nel plugin *Redirection* per non perdere i link e Google. |

Note:
- L'import scarica le immagini **dal vecchio sito**, quindi va fatto **prima di spegnerlo**.
- Categorie proposte, assegnate per parole chiave e da ricontrollare: FabLab Junior, Corsi e workshop, Eventi, Progetti, Vita del lab.
- Dopo l'import restano da fare a mano: il modulo nella pagina Contatti, la revisione dei titoli TUTTI MAIUSCOLI e lo statuto (verificare che sia aggiornato).

## 3. Hosting

Situazione attuale: il dominio e i DNS sono su **Ionos**. L'**email è su Google** (record MX `aspmx.l.google.com`), quindi **non dipende dall'hosting**: cambiando provider basta ricopiare i record MX/TXT. Il sito di prova `progetti.makerstation.it` su Ionos oggi è **in errore critico** (anche il login) e gira su PHP 8.0, che non è più supportato.

| | Costo/anno a regime (IVA esclusa)* | Pro | Contro |
|---|---|---|---|
| **Ionos** (attuale) | ~120 € (10 €/mese) | già attivo, dominio lì | caro per un sito piccolo, rinnovi alti, datacenter in Germania |
| **Aruba** Hosting WordPress | ~50 € (11,90 € il 1° anno) | il più economico, italiano, assistenza in italiano | pannello datato, assistenza lenta |
| **Infomaniak** Web hosting | ~69 € (5,75 €/mese, prezzo stabile) | ecologico, etico, prezzi senza promo-trappola, ottime prestazioni | assistenza in IT/EN/FR, sede in Svizzera |

\*Prezzi da verificare al momento dell'ordine: [Aruba](https://hosting.aruba.it/en/wordpress), [Infomaniak (comparativa)](https://www.leptidigital.fr/hebergement-web/meilleur-hebergeur-web-32073/), [Ionos rinnovi](https://supporthost.com/it/rinnovo-ionos/).

**Raccomandazione:** il sito è piccolo (≈160 MB di immagini, poco traffico), quindi basta il piano base di chiunque. Per un'associazione:
- **Infomaniak** se si vuole stabilità e coerenza con i valori (open, sostenibile).
- **Aruba** se conta solo il costo minimo e l'assistenza in italiano.

Entrambi costano circa la metà di Ionos. Il dominio può restare su Ionos (si cambiano solo i DNS) o essere trasferito insieme al resto.

### 3.1 Ipotesi "tutto su Aruba" (dominio + hosting)

**Situazione verificata al 15/12/2026:**
- Registrar: **Tucows** (= Hover). Il dominio scade l'**11/03/2027** e lo stato è `ok`.
- I DNS non sono su Hover ma **delegati ai nameserver Ionos** (`ns1045.ui-dns.*`). **Finché i NS puntano a Ionos, il contratto Ionos non va disdetto**, altrimenti si fermano sito **ed email**.
- Record attuali da preservare:

| Nome | Tipo | Valore | Note |
|---|---|---|---|
| `@` | MX 1 | `aspmx.l.google.com` | Google |
| `@` | MX 5 | `alt1.aspmx.l.google.com`, `alt2.aspmx.l.google.com` | Google |
| `@` | MX 10 | `alt3.aspmx.l.google.com`, `alt4.aspmx.l.google.com` | Google (in alternativa il solo `smtp.google.com` priorità 1) |
| `@` | TXT | `v=spf1 include:_spf.google.com ~all` | togliere `_spf-eu.ionos.com`, aggiungere Aruba solo se il sito invia posta dai server Aruba |
| `@` | TXT | `google-site-verification=iAhnhFLVNPj4O6BNmhSJm7eKRanVg6jXxHOpBC1GkJY` | verifica del dominio su Google: **non va perso** |
| `_dmarc` | TXT | `v=DMARC1; p=none;` | |
| `google._domainkey` | TXT | *(manca)* | **DKIM non attivo**: conviene generarlo da Google Admin durante il passaggio |
| `mail` | CNAME | `mail.hover.com.cust.hostedemail.com` | residuo della vecchia email Hover, si può eliminare |
| `progetti` | A | Ionos | da eliminare quando si chiude Ionos |
| TTL attuali | | MX 3600 s, A 300 s, TXT 60 s | |

**Valutazione:**

| | |
|---|---|
| ✅ Costo | Il piano WordPress Aruba (~50 €/anno + IVA a regime) **include il dominio**. Si eliminano Ionos (~120 €) e il rinnovo su Hover: risparmio di circa 150 €/anno. |
| ✅ Semplicità | Un solo fornitore, una sola fattura, pannello e assistenza in italiano. |
| ✅ .it | Il trasferimento verso Aruba è semplice: basta il codice AuthInfo, non c'è il blocco dei 60 giorni. |
| ⚠️ Email | Quando il trasferimento si completa, Aruba attiva i **propri DNS con i propri MX** (la sua posta). Finché non si rimettono gli MX di Google, la posta in arrivo può andare ad Aruba ed essere respinta. È l'unico vero rischio, e si gestisce con la procedura qui sotto. |
| ⚠️ Lock-in | Dominio e hosting restano legati: se l'hosting scade, si ferma anche il dominio. Andare via da Aruba in futuro richiede un altro trasferimento. |
| ⚠️ Contatti | Dopo il trasferimento i dati dell'intestatario vanno **confermati entro 15 giorni**, altrimenti il dominio viene sospeso. L'email dell'intestatario deve essere valida e **non su @makerstation.it** (es. una Gmail del presidente o del tesoriere), così resta raggiungibile anche se la posta del dominio ha problemi. |

**Verdetto:** l'ipotesi è fattibile e conviene, a patto di seguire la procedura per l'email.

### 3.2 Procedura per non perdere l'email Google

1. **Prima (1–2 settimane):**
   - Verificare in Hover che l'email dell'intestatario sia valida: lì arriva il codice AuthInfo.
   - Avere sotto mano l'accesso a **Google Admin** (admin.google.com) e al pannello Ionos.
   - Generare in Google Admin la chiave **DKIM** e annotarla, senza attivarla ancora.
   - Chiedere al supporto Aruba se si può **preconfigurare la zona DNS** prima che il trasferimento si completi, o almeno quanto dura la finestra.
2. **2 giorni prima, sulla zona Ionos:** alzare il TTL degli **MX a 86400** (24 h). I server di posta che li hanno in cache continueranno a usare Google per un giorno intero dopo il cambio dei NS: è un "cuscinetto". Le pagine del sito si installano prima su Aruba con un dominio provvisorio, mentre il sito vecchio resta dov'è.
3. **Ordine su Aruba:** "Hosting WordPress + trasferimento dominio" con il codice AuthInfo, **un giorno feriale di mattina**, con una persona pronta al pannello.
4. **Appena la zona Aruba è attiva** (si vede da "Gestisci DNS"):
   - eliminare gli MX di Aruba e inserire quelli di Google (tabella sopra);
   - inserire i TXT: SPF, `google-site-verification`, DMARC e DKIM;
   - puntare `@` e `www` all'hosting.
   Poi attivare DKIM da Google Admin.
5. **Verifica:** usare lo strumento **Google Admin Toolbox → Check MX** e inviare una mail di prova da un indirizzo esterno (es. Gmail personale) a info@makerstation.it.
6. **Solo dopo 3–4 giorni senza problemi:** disdire Ionos e lasciare scadere il dominio su Hover (o disattivarne il rinnovo automatico).

**Alternativa a rischio quasi zero**, se Aruba non permette di preconfigurare i DNS: spostare prima i DNS su un servizio gratuito e indipendente (es. Cloudflare), con tutti i record già copiati, e solo dopo trasferire il dominio su Aruba chiedendo di mantenere i nameserver esterni. È più passaggi, ma l'email non subisce interruzioni. Va verificato con Aruba che il piano scelto lo consenta.

Fonti: [Aruba – trasferimento dominio](https://guide.aruba.it/hosting-e-domini/gestione-domini/trasferimento-dominio/attuale-provider-ad-aruba), [Aruba – DNS per domini esterni](https://guide.aruba.it/hosting-e-domini/gestione-dns/caratteristiche-e-accesso/cosa-e-a-cosa-serve), [Google – record MX](https://knowledge.workspace.google.com/admin/domains/set-up-mx-records-for-google-workspace?hl=it), [Google – evitare problemi con gli MX](https://knowledge.workspace.google.com/admin/domains/avoid-issues-when-changing-mx-records?hl=it), [Google – trasferire il dominio](https://support.google.com/a/answer/171715?hl=it).

### 3.3 Stato attuale e DNSSEC

**Stato al 21/12/2026:**
- Il trasferimento è completato: registrar e DNS sono su **Aruba**, il dominio scade il 16/12/2027.
- L'email Google funziona ed è autenticata, verificata con una mail di prova: **DKIM pass** (selettore `google`), **SPF pass**, **DMARC pass**.
- La chiave DKIM non va rigenerata in Google Admin senza aggiornare subito il record `google._domainkey`.

**DNSSEC:** da attivare in Aruba → Gestione dominio → DNSSEC, quando il nuovo sito è online con i record definitivi.
Con registrar e DNS entrambi su Aruba, firme e chiavi sono gestite automaticamente.

> ⚠️ **Avvertenza DNSSEC.** Prima di **qualsiasi** cambio di nameserver (es. passaggio a Cloudflare) o trasferimento del dominio a un altro registrar:
> 1. **disattivare il DNSSEC** dal pannello Aruba;
> 2. **aspettare almeno 48 ore**, perché i record DS spariscano dalle cache del registro .it e dei resolver;
> 3. solo allora cambiare NS o avviare il trasferimento, poi eventualmente riattivare il DNSSEC presso il nuovo gestore.
>
> Se si salta questo passaggio, il dominio risulta "non valido" per i resolver che verificano il DNSSEC (Google, Cloudflare e molti provider). **Sito ed email smettono di funzionare insieme** finché la situazione non viene corretta.

Dopo l'attivazione, conviene verificare la catena con [DNSViz](https://dnsviz.net/d/makerstation.it/dnssec/) o [Verisign DNSSEC Debugger](https://dnssec-debugger.verisignlabs.com/makerstation.it).

## 4. WordPress: tema e design

**Tema:** **Twenty Twenty-Five** (tema a blocchi ufficiale, gratuito, mantenuto da WordPress), personalizzato da *Aspetto → Editor*: colori, font, header e footer. Niente page builder: è più facile da mantenere per dei volontari, più leggero e non ha versioni "Pro" a pagamento.
Alternativa se si vogliono più opzioni pronte per header e home: **Kadence** (versione gratuita).

**Colori**, partendo dal logo (verde `#82C518`):

| Ruolo | Colore | Contrasto su bianco |
|---|---|---|
| Verde brand (sfondi, fasce, bottoni con testo scuro) | `#82C518` | 2,1:1, non usarlo per testi |
| Verde scuro (link, titoli) | `#3F6B08` | 6,3:1 ✓ |
| Testo | `#1D2414` | 16:1 ✓ |
| Sfondo alternativo | `#F4F7EC` | — |
| Accento (call to action, "nuovo corso") | `#C2410C` (arancio scurito dal vecchio `#FF6600`) | 5,2:1 ✓ |

Su un bottone verde brand va il testo `#1D2414` (contrasto 7:1), non il bianco.

**Caratteri** (gratuiti, da **caricare in locale** con *Editor → Tipografia → Gestisci font*; caricarli da Google Fonts è un problema per il GDPR):
- Titoli: **Bricolage Grotesque** (carattere, "fatto a mano", si abbina al logo)
- Testo: **Atkinson Hyperlegible** o **Inter** (molto leggibili)

**Struttura proposta:** Home (chi siamo in breve + prossimi corsi + ultimi articoli), Chi siamo (con lo statuto come sottopagina), Attività (Workshop, FabLab Junior, Progetti), Blog, Contatti.

**Plugin minimi:** WordPress Importer, Redirection, un modulo contatti (Contact Form 7 o WPForms Lite), UpdraftPlus (backup), un anti-spam per il modulo. Il banner cookie non serve se non si usano Analytics o embed di terze parti.

## 5. Sito nuovo su Aruba (stato al 22/12/2026)

Hosting **WordPress gestito Aruba**, sito pubblico su https://www.makerstation.it. Il configuratore AI di Aruba (Extendify) aveva pubblicato pagine con dati inventati; tutto è stato sistemato via API REST.

**Accesso via API**: Application Password di un amministratore, salvata in un file `*.env` locale (escluso da git) con `WP_USER` e `WP_APP_PASSWORD`. Usare sempre `https://www.makerstation.it` (senza `www` il redirect fa perdere l'autenticazione).

**Fatto**
- Pagine finte del configuratore (Servizi, Prenotazione, Informazioni, Contatti, pagine biglietti), "Hello world!" e "Sample Page" spostate nel cestino. Copia locale dello stato precedente in `work/wp-snapshot-20261222/`.
- Impostazioni: fuso Europe/Rome, data `j F Y`, settimana da lunedì, commenti e ping chiusi.
- Tema Twenty Twenty-Five con palette e font del §4 (Bricolage Grotesque + Atkinson Hyperlegible Next, file `.woff2` ospitati sul sito, nessuna chiamata a Google).
- Import con `tools/import_rest.py` (al posto del file WXR): 7 pagine, 56 articoli con data originale, categorie, immagine in evidenza, galleria e video YouTube, 162 immagini originali. Il vecchio modulo ASP della pagina Contatti è stato rimosso e sostituito dal form WPForms.
- Home riscritta con contenuti reali, pagina **Notizie** (elenco articoli a griglia), menu principale, piè di pagina con sede, P. IVA, telefono 338 8343704, email e Facebook.
- Plugin **Redirection**: 301 da tutti i vecchi indirizzi `/ita/...`, da `index.asp?...pag=Blog/<ID>` all'articolo giusto, e regole generiche per `/ita/Blog`, `/ita/Home` e `index.asp`.
- Plugin disattivati: Extendify, LovedByAI, BeyondSEO, MonsterInsights, Metricool, Lazy Load, Sugar Calendar. Eliminati: Hello Dolly, Charitable.

Comando di import (rilanciabile: lo stato è in `work/import-state.json`):

```
python -I tools/import_rest.py work/crawl/content.json legacy <file.env> work/import-state.json
```

## 6. Prossimi passi

1. **Privacy e cookie policy**: la pagina Privacy è ancora in bozza con il testo standard. Configurare LegalBlink (o scrivere il testo) e pubblicarla prima di usare il form contatti.
2. **WP Mail SMTP**: configurarlo per inviare tramite Google Workspace, così le email del sito superano SPF/DKIM/DMARC. Verificare a chi arrivano le notifiche del form WPForms.
3. **Autenticazione a due fattori** per gli amministratori (Really Simple Security o plugin Two Factor).
4. Rivedere i testi delle pagine (Chi siamo, Le nostre attività, Progetti sono fermi a qualche anno fa) e le categorie assegnate automaticamente agli articoli.
5. Eliminare le foto di repertorio caricate dal configuratore e i plugin disattivati, se non servono.
6. Attivare DNSSEC su Aruba (vedi §3.3) e, dopo qualche settimana, portare DMARC a `p=quarantine`.
7. Avvisare 3pix delle webshell sul vecchio server e farlo spegnere.
