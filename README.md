# Home-Assistant

## Sähkönhinta mittari

Tämä repo sisältää yksinkertaisen komentorivityökalun, jonka avulla voi
selata esimerkkituntihintoja ja arvioida kulutusprofiilin kustannusta.

### Käyttö

1. Näytä tämän hetken hinta (pyöristetään käynnissä olevan tunnin alkuun):
   ```bash
   python cli.py current
   ```

2. Laske kustannus kulutusprofiilille (kWh per tunti muodossa `HH=kWh`):
   ```bash
   python cli.py plan --consumption "07=1.5,08=0.7,18=2.3"
   ```

3. Tulosta päivän halvimmat tunnit:
   ```bash
   python cli.py cheapest --count 3
   ```

Oletuksena hinnat luetaan tiedostosta `data/spot_prices.csv`, mutta
polun voi vaihtaa `--prices`-lipulla.
