# afcae-data

Liste des films classés par l'AFCAE (Association française des cinémas Art et Essai), convertie
chaque nuit en JSON à partir du fichier publié sur <https://www.art-et-essai.org/films>.

Source des données : AFCAE — art-et-essai.org.

## Fichier

`afcae.json` :

```json
{"films":[{"titre":"CLOSE","statut":"Recommandé Art et Essai","cineaste":"Lukas DHONT",
"visa":"152949","annee":"2022","sortie":"01/11/2022","soutiens":["Inédits"]}, …]}
```

| Clé | Contenu |
|---|---|
| `titre` | Titre (majuscules, tel que publié par l'AFCAE) |
| `statut` | `Recommandé Art et Essai`, `Non recommandé`, `En cours d'étude`, `En attente` |
| `cineaste` | Cinéaste(s) |
| `visa` | N° de visa CNC (chiffres uniquement) |
| `annee` | Année de production |
| `sortie` / `ressortie` | Dates au format `dd/MM/yyyy` |
| `labels` | Ex. `Label Recherche & Découverte` |
| `soutiens` | Soutiens AFCAE |

Les champs vides sont omis.

## Mise à jour

Le workflow `.github/workflows/update.yml` tourne chaque nuit et ne commite que si les données
ont changé. Lancement manuel : onglet *Actions* → *Run workflow*.

En local :

```sh
pip install xlrd==2.0.2
python update.py --out afcae.json
```
