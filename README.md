# Monitor Switcher

Een eenvoudige Windows-applicatie om snel tussen verschillende monitorinstellingen te schakelen met een moderne, donkere interface en system tray integratie.

![Platform](https://img.shields.io/badge/platform-Windows-blue)
![Python](https://img.shields.io/badge/python-3.8+-green)
![License](https://img.shields.io/badge/license-MIT-orange)

## ⚠️ Belangrijke opmerking

**Deze applicatie werkt alleen op Windows!** Het gebruikt Windows-specifieke functionaliteit (`DisplaySwitch.exe` en het Windows Registry) om monitorconfiguraties te beheren.

## ✨ Features

- 🖥️ **Snel schakelen** tussen interne en externe monitor
- 🎨 **Modern donker design** met een gebruiksvriendelijke interface
- 📝 **Aangepaste namen** voor je monitoren
- 🔔 **Notificaties** bij het wisselen (optioneel uit te schakelen)
- 🚀 **Autostart** met Windows (optioneel)
- 💾 **Persistent** - onthoudt je voorkeursinstellingen
- 🔽 **System tray** - blijft onzichtbaar draaien in de achtergrond
- ⚡ **Sneltoegangen** vanuit de system tray

## 📋 Vereisten

- Windows 10 of hoger
- Python 3.8 of hoger (alleen voor ontwikkeling)

## 🚀 Installatie

### Optie 1: Vanuit broncode (voor ontwikkelaars)

1. **Clone of download** dit project

2. **Installeer dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

3. **Start de applicatie:**
   ```powershell
   python monitor_switcher.py
   ```

### Optie 2: Executable (aanbevolen voor eindgebruikers)

Je kunt een standalone `.exe` bestand maken met PyInstaller:

```powershell
pip install pyinstaller
pyinstaller --onefile --windowed --add-data "assets;assets" --icon=assets/monitor_switcher.ico monitor_switcher.py
```

De `.exe` vindt je dan in de `dist` map.

## 📖 Gebruik

### Eerste keer opstarten

1. Start de applicatie
2. Geef je monitoren aangepaste namen (bijv. "Werk Monitor" en "Gaming Monitor")
3. Klik op een knop om naar die monitor te schakelen

### Functies

#### Monitoren wisselen
- Klik op **"Activeer [Monitor naam]"** om naar die monitor te schakelen
- De actieve monitor wordt gemarkeerd met een groen icoon
- De inactieve monitor wordt gemarkeerd met een grijs icoon

#### System Tray
- Minimaliseer het venster om de app in de system tray te laten draaien
- Rechtsklik op het tray-icoon voor snelle acties:
  - Schakel direct tussen monitoren
  - Open de hoofdapp
  - Sluit de applicatie
- Het tray-icoon toont welke monitor actief is (1 of 2)

#### Instellingen
- **Start automatisch met Windows**: Schakel in om de app bij het opstarten te laden
- **Toon meldingen bij wisselen**: Schakel uit voor een stille modus zonder pop-ups

### Configuratie

De applicatie slaat je instellingen automatisch op in:
```
%APPDATA%\MonitorSwitcher\monitor_config.json
```

Deze configuratie bevat:
- Namen van je monitoren
- Laatst actieve monitor
- Notificatie-voorkeur

## 🛠️ Technische details

### Dependencies

- **PyQt6** - Voor de grafische interface
- **Windows Registry** - Voor autostart functionaliteit
- **DisplaySwitch.exe** - Windows systeemtool voor monitorwisseling

### Monitorinstellingen

De app gebruikt Windows' ingebouwde `DisplaySwitch.exe` met deze opties:
- `/internal` - Alleen interne monitor (laptop scherm)
- `/external` - Alleen externe monitor

### Bestanden

- `monitor_switcher.py` - Hoofdapplicatie
- `requirements.txt` - Python dependencies
- `assets/` - Map met iconen en afbeeldingen
  - `monitor_on.png` - Icoon voor actieve monitor
  - `monitor_off.png` - Icoon voor inactieve monitor
  - `monitor_switcher.ico` - Applicatie icoon
- `monitor_config.json` - Configuratiebestand (automatisch aangemaakt)

## 🎯 Use Cases

- **Laptop gebruikers** die wisselen tussen werken op het laptop scherm en een extern scherm
- **Dual-setup gebruikers** die verschillende setups hebben voor werk en gaming
- **Presentaties** - snel schakelen tussen laptop scherm en projector
- **Iedereen** die regelmatig tussen monitorinstellingen wisselt

## 🐛 Troubleshooting

### "DisplaySwitch.exe is niet gevonden"
Dit betekent dat Windows' DisplaySwitch tool niet beschikbaar is. Dit zou normaal gesproken niet moeten gebeuren op een standaard Windows-installatie. Controleer of je Windows-installatie compleet is.

### App start niet bij Windows opstarten
1. Controleer of de checkbox "Start automatisch met Windows" is ingeschakeld
2. Open Registry Editor en ga naar: `HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run`
3. Controleer of er een waarde "MonitorSwitcher" bestaat

### Configuratie resetten
Verwijder het bestand: `%APPDATA%\MonitorSwitcher\monitor_config.json`

## 📝 Licentie

Dit project is gelicenseerd onder de MIT License - zie het [LICENSE](LICENSE) bestand voor details.

## 🤝 Bijdragen

Bijdragen zijn welkom! Voel je vrij om issues te openen of pull requests in te dienen.

## 💡 Tips

- Gebruik beschrijvende namen voor je monitoren voor snelle herkenning
- Laat de app in de system tray draaien voor snelle toegang
- Schakel notificaties uit als je geen pop-ups wilt zien
- Voeg de app toe aan autostart als je hem vaak gebruikt

## 📞 Contact

Voor vragen, suggesties of problemen, open een issue in de GitHub repository.

---

Gemaakt met ❤️ voor Windows gebruikers die snel tussen monitoren willen schakelen
