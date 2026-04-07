# Python Quiz Game (Tkinter + CustomTkinter)

Moderní kvíz hra v Pythonu s:
- bodováním podle času,
- šipkovým bonusem,
- více typy otázek,
- obrázkovým odhalováním,
- čistším rozhraním postaveným na `customtkinter`.

## Požadavky

- Python 3.13 nebo novější
- Balíčky z `requirements.txt`

## Instalace

```bash
pip install -r requirements.txt
```

## Spuštění

```bash
python main.py
```

## Ovládání

- Vyber nebo napiš odpověď podle typu otázky.
- U šipkového bonusu stiskni zobrazené šipky ve správném pořadí.
- Když bonus splníš, získáš dvojnásobek bodů.
- Když bonus selžeš, odpověď je bodovaná jen na polovinu.

## `questions.json`

Soubor musí obsahovat seznam objektů otázek.

Povinná pole:
- `id` - jedinečný textový identifikátor
- `type` - `multiple_choice`, `true_false`, `typing`, `image_reveal`
- `question` - text otázky
- `points` - celé číslo >= 0

Volitelné pole:
- `timer` - kladné celé číslo, které určuje čas na otázku a zároveň mění výsledné body podle délky času

Pole podle typu:
- `multiple_choice`: `choices` a `answer`
- `true_false`: `answer` jako `true` nebo `false`
- `typing`: `answer`
- `image_reveal`: `answer` a volitelně `image`

## Obrázkové otázky

- Obrázky ukládej do složky `assets/`.
- Doporučený formát je `PNG`.
- Když obrázek chybí, hra zobrazí náhradní náhled, aby otázka zůstala hratelná.

## Poznámky

- Hra náhodně promíchá pořadí otázek při každém spuštění.
- ID otázek musí být jedinečná.
- Všechny texty v rozhraní jsou v češtině.
