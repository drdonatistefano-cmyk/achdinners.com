# Rassegna stampa: candidati da valutare

Ultimo giro: 2027-01-02  
Candidati in attesa di giudizio: **168** (nuovi in questo giro: 14)  
Pagine-elenco delle guide nuove o cambiate: **11** (identitagolose-guide, identitagolose-italia, lespresso-attualita, 50topitaly, carlino-cosafare, ilnordest-sapori, giornaledibrescia-cucina, arezzo24-winefood, siviaggia-notizie, mentelocale-milano, ladige-cronaca)

| Testata | Candidati |
|---|---:|
| Luciano Pignataro Wine Blog | 69 |
| Scatti di Gusto | 42 |
| Gambero Rosso | 32 |
| SiciliaFan | 5 |
| Ristorazione Italiana Magazine | 4 |
| Dissapore | 3 |
| il Forchettiere | 3 |
| Carlo Zucchetti | 3 |
| Avolanews | 2 |
| Puntarella Rossa | 2 |
| greenMe | 2 |
| QuiBrescia | 1 |

Province toccate: RM (29), NA (22), MI (14), AV (9), TO (7), SA (7), BS (6), AL (5), PV (4), SI (4), MO (4), ME (4), FR (3), CS (3), PA (3), AO (2), CO (2), VE (2), SR (2), CT (2)

Il testo di ogni articolo e' gia' salvato in `rassegna/testi/<file>.txt` (colonna `testo` del CSV) e quello delle pagine-elenco nuove o cambiate in `rassegna/elenchi/<id>.txt`: **non serve aprire nessun sito**, si leggono da file.

Un file che finisce in `.feed.txt` contiene solo il riassunto del feed, perche' la pagina non si e' aperta: basta per capire di che cosa parla l'articolo, non per estrarne un elenco. Un candidato con la colonna `testo` vuota si giudica dal titolo, oppure si lascia «da valutare» per il giro dopo.

GitHub prepara i candidati, non decide. La sessione settimanale legge questo elenco, controlla l'abbinamento e scrive le citazioni valide nel formato di `GUIDE_DA_CERCARE.md`. Gli abbinamenti segnati «solo nome, da controllare» vanno verificati con piu' attenzione: manca la conferma del comune.

Esclusi per regola: TripAdvisor, TheFork, Sluurpy, Restaurant Guru e simili, contenuti sponsorizzati o pubbliredazionali, articoli senza data e articoli di oltre 45 giorni fa.
