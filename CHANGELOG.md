# Changelog

Alle nennenswerten Änderungen an cesma-ng werden in dieser Datei dokumentiert.

Das Format basiert auf [Keep a Changelog](https://keepachangelog.com/de/1.0.0/),
und dieses Projekt hält sich an [Semantic Versioning](https://semver.org/lang/de/).
Die Neuigkeiten in der Anwendung werden aus dieser Datei erzeugt.

## [Unreleased]

## [0.24.0] - 2026-12-09

### Geändert

- Dashboard: Die Kacheln mit Warnung („Uplinks down“, „PoE-Fehler“, „Switch ohne aktuelles Backup“) öffnen jetzt eine Liste der Betroffenen statt einer allgemeinen Seite. Dort steht, welcher Uplink an welchem Switch down ist, seit wann und welcher Nachbar dort zuletzt hing. Außerdem zeigt sie, welche Ports einen PoE-Fehler haben und welche Switches kein aktuelles Backup haben, mit dem Datum des letzten Backups oder der Fehlermeldung. Jeder Eintrag führt direkt zum Port oder zum Switch

## [0.23.0] - 2026-12-09

### Geändert

- Switch-Seite, Reiter „Ports“: Die Port-Liste hat keine eigene Bildlaufleiste mehr. Sie ist so lang wie nötig, und nur die Seite scrollt. Auf breiten Bildschirmen bleibt die Kopfzeile beim Scrollen unter der oberen Leiste stehen
- Port-Details: Die MAC-Adressen der Geräte am Port, aktuell und im Verlauf, sind Links. Sie öffnen die Client-Liste mit der Suche nach dieser MAC-Adresse
- Aufträge starten deutlich schneller. Der Hintergrunddienst schaut jetzt jede halbe Sekunde nach neuen Aufträgen statt alle zwei Sekunden. Geplante Aufgaben wie die Gateway-Abfrage, die Switch-Suche oder das nächtliche Backup halten Aufträge nicht mehr auf, denn sie laufen jetzt nebenher. Die Auftragsleiste fragt bei laufenden Aufträgen jede Sekunde nach dem Stand

### Behoben

- Port-Details im Dark Mode: Die aufgeklappten Details wurden beim Darüberfahren mit der Maus weiß

## [0.22.0] - 2026-12-08

### Hinzugefügt

- Datenumzug (Systemeinstellungen, nur Superadmins): Alle Daten der Instanz lassen sich als ZIP-Datei exportieren und auf einem anderen Server wieder einspielen, zum Beispiel beim Umzug auf einen Produktivserver. Mitgenommen werden Benutzer, Rechte, Geräte, Backups, Aufträge und das Protokoll, auf Wunsch auch die Port-Statistik. Passwörter, Schlüssel und Backups sind in der Datei mit einer selbst gewählten Passphrase verschlüsselt. Vor dem Import zeigt die Seite, was die Datei enthält. Der Import ersetzt alle Daten, danach melden sich alle neu an. Auf der Kommandozeile geht das auch: `cesma export` und `cesma import`

### Geändert

- Anmeldeseite: Die Überschrift „Anmelden“ steht jetzt im Anmeldefeld über Benutzername und Passwort statt darüber

## [0.21.0] - 2026-11-27

### Hinzugefügt

- Switch-Seite, Reiter „Backups“: „Diesen Switch sichern“ startet ein Backup nur für diesen Switch. In der Auftragsleiste steht bei Backups einzelner Switches jetzt deren Name

### Geändert

- Ladekreise: Der bewegte Teil läuft jetzt genau auf dem grauen Ring statt weiter innen
- Switchports, Live-Ansicht: Jeder Port mit Link hat wie am echten Switch eine grüne LED, die blinkt – jeder Port in seinem eigenen Takt. Ports ohne Link haben keine LED. Deaktivierte Ports sind deutlich rot umrandet (auch außerhalb der Live-Ansicht). Wer im Betriebssystem „Bewegung reduzieren“ eingestellt hat, sieht die LED ruhig leuchten
- Switchports: PoE wird je Port als Blitz angezeigt statt als Punkt – grün, wenn der Port Strom liefert, rot bei einem PoE-Fehler, blass bei PoE ohne Last

### Behoben

- Suche (Strg+K) findet VLANs jetzt auch nach Name und Beschreibung, nicht nur nach Nummer, und auch VLANs aus der VLAN-Liste des Standorts, die noch auf keinem Switch liegen. Jedes VLAN erscheint einmal pro Standort mit der Zahl der Switches, auf denen es liegt, statt einmal je Switch. Bei einer reinen Zahl stehen die VLANs oben. Ein Treffer öffnet die Seite „VLANs“ gefiltert auf dieses VLAN; liegt es nur auf Switches und nicht in der Liste, öffnet er einen Switch mit diesem VLAN
- VLAN-Abgleich auf HP/Aruba-Switches (ArubaOS-Switch, z. B. 2530): Das Umbenennen eines vorhandenen VLANs scheiterte mit „HTTP 400 vlan_id is missing“, weil der Switch die VLAN-ID auch im Inhalt der Anfrage erwartet. Damit brach der Abgleich auf diesen Switches beim ersten umzubenennenden VLAN ab
- Fehlgeschlagene Aufträge: Das Protokoll mit dem Grund je Switch war aus der Auftragsleiste nicht erreichbar. Ein Klick auf einen Auftrag klappt jetzt sein Protokoll auf, fehlgeschlagene Switches sind rot markiert. Die Fehlermeldung nennt die betroffenen Switches direkt („20 of 29 switch(es) failed: sw01, sw07, …“) statt nur „see log“, und eine Zeitüberschreitung steht als „no answer from the switch within … s“ im Protokoll statt als leere Meldung. Der Link „Auf der Seite ‚Aufträge‘ öffnen“ zeigt den Auftrag auch dann, wenn er zu einem anderen Standort gehört
- Berichte laden auch an großen Standorten schnell. Für „Port-Fehler“ wurden bisher alle Zählerstände der letzten 24 Stunden geladen und einzeln verrechnet; jetzt rechnet die Datenbank, und nur Ports, deren Fehlerzähler sich überhaupt verändert hat, werden genau ausgewertet. Bei 120 Switches mit 6.400 Ports sinkt die Ladezeit von 17 Sekunden auf etwa eine Sekunde, bei wenigen fehlerhaften Ports auf ein Zehntel davon

### Entfernt

- Backups wiederherstellen: Der Knopf in den Backup-Listen ist weg, und auch über die API lässt sich kein Backup mehr auf einen Switch zurückspielen. Herunterladen und Vergleichen bleiben

## [0.20.0] - 2026-11-26

### Hinzugefügt

- Auftragsleiste am unteren Bildschirmrand (wie „Letzte Aufgaben“ in vCenter): zeigt die letzten Aufträge aller sichtbaren Standorte mit Ziel, Fortschritt, wer sie gestartet hat, wann und wie lange sie gedauert haben. Eingeklappt bleibt eine Zeile mit den laufenden und wartenden Aufträgen. Ein Klick auf den Auftrag öffnet sein Protokoll, ein Klick auf das Ziel den Switch

### Geändert

- Port-Änderungen (Dialog sowie „Aktivieren“/„Deaktivieren“ in der Auswahl) und das Umbenennen eines Switches laufen jetzt als Auftrag im Hintergrund: Der Dialog schließt sofort nach „Übernehmen“, der Auftrag erscheint unten in der Auftragsleiste. Fehler in der Eingabe meldet der Dialog weiterhin direkt. Ist der Auftrag fertig, lädt die Switch-Seite neu; eigene Aufträge melden ihr Ende zusätzlich als Hinweis
- Solche kurzen Änderungen warten nicht auf lange Aufträge wie das nächtliche Backup: Bis zu vier laufen gleichzeitig, pro Switch immer nur eine

## [0.19.0] - 2026-11-26

### Hinzugefügt

- Port-Tabelle: Filter pro Spalte. „Spaltenfilter“ blendet unter den Spaltenköpfen eine Filterzeile ein. In den VLAN-Spalten findet `555` genau die Ports mit VLAN 555, `10, 20-29` eines davon, ein Text den VLAN-Namen, `!555` die Ports ohne VLAN 555 und `-` die Ports ohne VLAN in dieser Spalte. Port, Beschreibung und Nachbar filtern nach Text (`!` schließt aus), Status und PoE per Auswahl. Die Filter stehen in der Adresse, „Filter zurücksetzen“ leert alle

### Geändert

- Topologie: Statt als Stern stehen die Switches jetzt in Ebenen – der Core-Switch oben, jede weitere LLDP-Ebene darunter. Die Reihenfolge ist so gewählt, dass sich möglichst wenige Linien kreuzen, auch bei redundanten Verbindungen; Verbindungen über mehrere Ebenen bekommen auf den Ebenen dazwischen einen eigenen Platz mit Knick, statt quer durch andere Switches zu laufen. Ein zweiter Core-Switch steht zwischen dem Core und den Switches, die an beiden hängen. „Oben“ (vorher „Zentrum“) legt fest, welcher Switch ganz oben steht

## [0.18.0] - 2026-11-26

### Hinzugefügt

- Die Suche (Strg+K oder `/`) springt auch zu Seiten: z. B. „ber“ und Enter öffnet die Berichte
- Der Browser-Tab zeigt Seite und Standort, z. B. „Switches · Hauptstandort · cesma-ng“, so lassen sich mehrere offene Tabs unterscheiden
- Die Bereiche der Seitenleiste lassen sich per Klick auf die Überschrift einklappen; der Browser merkt sich das, die aktuelle Seite bleibt sichtbar
- Benachrichtigungen zeigen auch in der Seitenleiste die Zahl der offenen Meldungen
- Die Seite eines Switches aktualisiert sich alle 30 Sekunden selbst, solange der Browser-Tab sichtbar ist. Neben „Aktualisieren“ lässt sich das anhalten; die Kopfzeile zeigt, wie alt die Daten sind
- Mehrere Ports auf einmal: In der Auswahlleiste lassen sich die markierten Ports direkt aktivieren oder deaktivieren (mit Rückfrage und Warnung bei Uplinks). Im Bearbeiten-Dialog lässt sich für alle Ports dieselbe Beschreibung setzen
- Port bearbeiten: „VLANs übernehmen von …“ übernimmt untagged und tagged VLANs eines anderen Ports dieses Switches
- Dialoge fragen vor dem Schließen mit Esc, X oder Klick daneben, wenn Eingaben noch nicht gespeichert sind; auch Neuladen oder Schließen des Tabs fragt dann nach

### Geändert

- Zeitangaben in den Tabellen sind relativ, z. B. „vor 5 Min.“ oder „gestern“; ältere als eine Woche zeigen das Datum. Das genaue Datum steht im Tooltip. Betrifft Switch-Liste, Clients, Backups, Protokoll, Benachrichtigungen, Aufträge, Berichte, Konfig-Regeln, Port-Status und die Verwaltung
- Suche, Filter und Sortierung stehen in der Adresse (z. B. `/vlans?q=10-20&sort=-name`): Sie bleiben beim Neuladen und bei „Zurück“ erhalten, und der Link zeigt anderen dieselbe Ansicht. Gilt für Switches, Switchports, Clients, VLANs und Portprofile, Konfig-Regeln, Protokoll, Benachrichtigungen, Backups und die Tabellen eines Switches
- Ein Dialog schließt nicht mehr, wenn man in einem Feld Text markiert und die Maus außerhalb loslässt

- Neuer Bereich „Überwachung“ in der Seitenleiste mit Benachrichtigungen, Konfig-Regeln, Berichten und Protokoll. Die Netzwerk-Seiten stehen darüber in der Reihenfolge Übersicht, Switches, Switchports, Clients, VLANs, Topologie, Backups
- Der Menüpunkt bleibt auch auf Unterseiten markiert, z. B. „Switches“ auf der Seite eines Switches
- Beim Wechsel auf eine andere Seite beginnt sie oben; „Zurück“ springt an die alte Stelle
- Die Suche nennt Treffer „Switch“ statt „Gerät“

## [0.17.1] - 2026-11-26

### Behoben

- HP/Aruba 2530: Backups, Änderungen und Login-Test scheiterten mit „GET /rest/version: HTTP 400 … Please login to access the resource“, wenn die Firmware die API-Version erst nach der Anmeldung verrät. Cesma nutzt dann wie cesma-on-premise die API-Version v7

## [0.17.0] - 2026-11-25

### Hinzugefügt

- Tabellen lassen sich per Klick auf die Spaltenüberschrift sortieren: Ports, VLANs, MAC-Adressen und Nachbarn eines Switches, VLANs und Portprofile des Standorts, Backups sowie Benutzer, Zugangsprofile, SSH-Schlüssel, MAC-Typen und Gateways. Leere Werte stehen immer unten
- VLAN-Tabellen haben ein Suchfeld. Eine Zahlenliste zeigt genau diese VLANs, z. B. `10, 20-29` – das gilt auch für die VLAN-Liste beim Bearbeiten eines Ports
- VLANs des Standorts: Filter „Nicht auf allen Switches“, „Mit Namensabweichung“, „Client-VLAN“ und „Scan“; die Suche gilt auch für die Portprofile
- Die Nachbarn (LLDP) eines Switches lassen sich durchsuchen
- Switch-Liste: neue Spalte „Gebäude / Raum“
- CSV-Export für die Switch-Liste, die Clients, die VLANs und Portprofile des Standorts sowie Ports, VLANs, MAC-Adressen und Nachbarn eines Switches. Exportiert werden die gerade gefilterten und sortierten Zeilen mit allen Spalten, bei den Clients alle Treffer der Suche und nicht nur die angezeigte Seite. Die Datei lässt sich direkt in Excel öffnen
- Spalten ein- und ausblenden in der Switch-Liste und der Port-Tabelle; die Auswahl merkt sich der Browser
- Ports dauerhaft an ein Port-Profil binden: Beim Anwenden eines Profils lässt sich „Dauerhaft an dieses Profil binden“ wählen. Gebundene Ports sind in der Port-Tabelle mit einem Ketten-Symbol markiert, ihre VLANs und Beschreibung lassen sich nicht mehr einzeln ändern (Ein-/Ausschalten bleibt möglich). Ändert man VLANs oder Beschreibung des Profils, überträgt ein Auftrag die Änderung automatisch auf alle gebundenen Ports aller Switches des Standorts. Die Profilliste zeigt die Zahl der gebundenen Ports und kann ein Profil erneut übertragen, z. B. nachdem ein Switch offline war. „Bindung lösen“ und das Löschen des Profils geben die Ports frei, ohne die Konfiguration auf dem Switch zu ändern. „VLANs auch auf Uplinks taggen“ lässt gebundene Ports aus
- Login-Test pro Switch: Cesma meldet sich stündlich so an, wie es auch Änderungen ausführt (SSH oder API), und gleich wieder ab. Scheitert das, zeigen Switch-Liste und Switch-Seite den Hinweis „Anmeldung am Switch fehlgeschlagen“ mit der Meldung des Switches. Fehlversuche werden mit wachsendem Abstand wiederholt, damit Konten auf dem Switch nicht gesperrt werden. „Aktualisieren“ testet sofort; das Intervall stellt `CESMA_POLL_LOGIN_INTERVAL` ein
- Der Port-Dialog zeigt Fehler direkt in der Maske an

### Geändert

- Das Übertragen der SSH-Schlüssel auf die Switches ist vorerst abgeschaltet; die Knöpfe sind ausgeblendet. Einschalten mit `CESMA_SSH_KEY_PUSH_ENABLED=true`

### Behoben

- Port-Änderungen meldeten manchmal „HTTP 500“, obwohl der Switch sie übernommen hatte (oft beim Aruba CX). Fragte der Poller den Switch ab, während Cesma noch speicherte, trug er die neuen VLANs zuerst ein, und Cesma scheiterte dann an doppelten Einträgen. Die Änderung gilt jetzt als erfolgreich und steht im Protokoll
- Eine fehlgeschlagene SSH-Anmeldung (falsches Passwort) erschien als „HTTP 500“; jetzt kommt die Meldung des Switches, und die fehlgeschlagene Änderung steht im Protokoll
- Unerwartete Fehler zeigen statt „HTTP 500“ die Ursache
- Meldungen erschienen hinter geöffneten Dialogen; sie stehen jetzt im obersten Dialog

## [0.16.0] - 2026-11-24

### Hinzugefügt

- Switchports: Suchfeld für die Switches (Name, Modell, Gebäude, Raum)
- Die Suche in der Switch-Liste findet Switches jetzt auch über Gebäude, Raum und Standortnotiz

### Geändert

- Der Menüpunkt „Geräte“ heißt jetzt „Switches“
- Port bearbeiten: „Nur zugewiesene“ ist in der VLAN-Liste nicht mehr vorausgewählt. Ist der Haken gesetzt, durchsucht das Suchfeld nur noch die zugewiesenen VLANs

## [0.15.0] - 2026-11-17

### Hinzugefügt

- Eigene API-Zugangsdaten pro Switch (HP/Aruba): Im Gerätedialog lassen sich API-Benutzer und -Passwort direkt am Switch hinterlegen. Sie haben Vorrang vor dem Zugangsprofil, das weiterhin SNMP und SSH liefert – für Switches mit individuellen Passwörtern ist so kein eigenes Profil pro Gerät mehr nötig. Ein leeres Feld übernimmt den Wert aus dem Profil. Setzen dürfen das nur Super-Administratoren; das Passwort wird verschlüsselt gespeichert und nie angezeigt oder protokolliert

## [0.14.6] - 2026-11-11

### Behoben

- Dell N1500: Den Schlüssel überträgt Cesma bei `key-string` jetzt ohne Anführungszeichen, wie es der Switch beschreibt („UU-encoded DER“)

## [0.14.5] - 2026-11-11

### Behoben

- Dell N1500: Cesmas Schlüssel wurde nicht hinterlegt („Command not found“), weil DNOS 6 `crypto key pubkey-chain ssh` nur zusammen mit `user-key` in einer Zeile annimmt

## [0.14.4] - 2026-11-11

### Sicherheit

- Beim Übertragen der SSH-Schlüssel schickt Cesma seinen eigenen öffentlichen Schlüssel aus dem Zugangsprofil immer mit. Vorher hätte die erste erfolgreiche Übertragung ihn entfernt, und auf Switches ohne Passwort-Login hätte Cesma sich selbst ausgesperrt

## [0.14.3] - 2026-11-11

### Behoben

- Aruba CX: Das Speichern in die Startkonfiguration (nach Portänderungen, SSH-Schlüsseln und Wiederherstellung) brach nach 30 Sekunden ab; es darf jetzt bis zu 2 Minuten dauern
- Zeitüberschreitungen bei REST-Aufrufen stehen jetzt als „ReadTimeout“ o. ä. im Protokoll statt einer leeren Meldung

## [0.14.2] - 2026-11-11

### Behoben

- SSH-Schlüssel übertragen auf Aruba CX schlug mit „Invalid internal type value“ fehl: Der Switch erwartet die Schlüssel nummeriert („1“, „2“, …), nicht als Liste

## [0.14.1] - 2026-11-11

### Behoben

- SSH-Schlüssel übertragen auf ArubaOS-Switch schlug mit „HTTP 500“ fehl, weil Cesma die Anmeldeeinstellung des Switches in einem Format schrieb, das der Switch nicht kennt

### Geändert

- ArubaOS-Switch: Cesma lädt beim Übertragen nur noch die Schlüssel hoch und ändert die Anmeldemethoden des Switches nicht mehr. Ob Schlüssel und Passwort erlaubt sind, wird einmal am Switch eingestellt (`aaa authentication ssh login public-key local`)

## [0.14.0] - 2026-11-11

### Hinzugefügt

- SSH-Schlüssel übertragen auf Dell OS10: alle Schlüssel der Liste als Schlüsseldatei des SSH-Benutzers (per SFTP)
- SSH-Schlüssel übertragen auf Dell N1500: DNOS 6 speichert nur einen RSA-Schlüssel je Benutzer, deshalb wird dort Cesmas eigener Schlüssel hinterlegt und die Anmeldung per Schlüssel eingeschaltet
- Zugangsprofile: Cesma kann ein eigenes RSA-Schlüsselpaar erzeugen; der öffentliche Schlüssel wird angezeigt und lässt sich kopieren

### Geändert

- ArubaOS-Switch: Nach dem Übertragen der Schlüssel bleibt die bisherige Anmeldung (Passwort, RADIUS oder TACACS) als zweite Methode erlaubt; vorher war danach nur noch die Anmeldung per Schlüssel möglich

## [0.13.0] - 2026-11-11

### Geändert

- SSH-Schlüssel sind jetzt eine gemeinsame Liste: Alle Benutzer sehen alle Schlüssel und tragen ihren eigenen ein, auch ohne Rolle an einem Standort. „SSH-Schlüssel übertragen“ spielt alle Schlüssel der Liste auf die Switches; Schlüssel deaktivierter Benutzer bleiben außen vor
- Löschen dürfen weiterhin nur der Besitzer und Super-Administratoren

### Entfernt

- Das Recht „SSH-Zugang“ in den Rollen; es wird bei der Aktualisierung aus allen Rollen entfernt

## [0.12.0] - 2026-11-11

### Hinzugefügt

- Aruba CX (AOS-CX): VLANs mit Namen, untagged/tagged je Port und native VLAN werden jetzt gelesen; mit einem Mitschnitt eines Aruba 6100 geprüft (Ports, VLANs, MAC-Tabelle, LLDP, ARP, Uplinks)

### Sicherheit

- Die Anonymisierung von Mitschnitten ersetzt den Hostnamen auch in der Systembeschreibung (bei AOS-CX identisch)

## [0.11.2] - 2026-11-11

### Geändert

- Aruba 2930F (ArubaOS-Switch) mit einem echten Mitschnitt geprüft: Erkennung, Ports, Trunk, VLANs, MAC-Tabelle und LLDP werden vollständig gelesen

### Sicherheit

- Switch-Mitschnitte werden nicht mehr im Repository veröffentlicht, auch nicht anonymisiert; sie liegen nur lokal
- Die Anonymisierung ersetzt jetzt auch die Portbeschreibungen von LLDP-Nachbarn

## [0.11.1] - 2026-11-11

### Geändert

- Protokoll und „Letzte Ereignisse“ auf Deutsch, auch für bereits vorhandene Einträge; Namen, Befehle und technische Fehlermeldungen bleiben wie aufgezeichnet

## [0.11.0] - 2026-11-10

### Hinzugefügt

- Übersicht: zweite Reihe Kennzahlen – aktive Ports (mit Auslastungsbalken und Anzahl freier Ports), Uplinks, aktive Clients, PoE, Backups der letzten 24 h, offene Benachrichtigungen, Link-Wechsel und VLANs; jede Kachel führt zur passenden Seite, Probleme sind mit Symbol markiert
- Übersicht: „Alle im Protokoll“ bei den letzten Ereignissen

## [0.10.0] - 2026-11-10

### Hinzugefügt

- Übersicht: die Kennzahlen (Online, Offline, …) sind anklickbar und öffnen die passend gefilterte Geräteliste
- Geräteliste: Filter nach Status

### Geändert

- Ruhigeres Erscheinungsbild: gedecktes Blau als Akzentfarbe, flachere Karten, kompaktere Tabellen mit vertikal zentrierten Zeilen und Spaltenköpfen in normaler Schreibweise
- Herstellernamen gekürzt und lesbar („KONICA MINOLTA HOLDINGS, INC.“ → „Konica Minolta“), voller Name als Tooltip
- Monospace-Schrift nur noch für MAC-Adressen und Konfigurationen; VLAN-IDs, IPs und Portnamen in normaler Schrift mit Tabellenziffern
- Geräteseite: seltene Aktionen (SSH-Schlüssel übertragen, Umbenennen, Löschen) im Menü „Mehr“
- Kürzere, sachlichere Hinweistexte; Ein- und Mehrzahl statt „Gerät(e)“ / „Port(s)“

## [0.9.1] - 2026-11-10

### Geändert

- Port-Erkennung: Knopf „Port bearbeiten“ öffnet den Port auf der Geräteseite direkt im Bearbeiten-Dialog (VLANs, Beschreibung, Status); zusätzlich „Port öffnen“
- Port-Erkennung: zeigt neben dem untagged VLAN auch die tagged VLANs des Ports

### Behoben

- Port-Erkennung: ein Port wurde doppelt angezeigt, wenn der Link beim Einstecken kurz flatterte (oder das normale Polling den Wechsel ebenfalls sah); jetzt ein Eintrag pro Port, bei mehreren Link-Ups mit Hinweis „2× up“
- Port-Dialog per Direktlink geöffnet: alle VLANs galten als „geändert“ und der aktuelle VLAN-Stand des Ports fehlte

## [0.9.0] - 2026-11-10

### Hinzugefügt

- Port-Erkennung (Switchports): Jemand steckt irgendwo ein Gerät ein, ein anderer schaltet in cesma-ng die Erkennung ein und sieht live, welcher Port gerade auf UP gegangen ist – mit Switch, Port, Standort, VLAN und dem angeschlossenen Gerät (Hostname/IP, MAC, Hersteller); der Port blinkt zusätzlich in der Frontansicht. Dafür wird alle 5 Sekunden nur der Link-Status der Switches des Standorts abgefragt, die MAC-Tabelle eines Switches nur, wenn dort ein Port neu aktiv ist; mehrere Zuschauer teilen sich die Abfragen, nach 15 Minuten schaltet sich die Erkennung ab. Die Änderungen landen auch im Port-Verlauf.

## [0.8.0] - 2026-11-10

### Hinzugefügt

- Switchports: Infokarte beim Überfahren eines Ports – zeigt sofort, welche Geräte verbunden sind (Hostname/IP, MAC, Hersteller, „+ n weitere“), den LLDP-Nachbarn (z. B. Switch oder Access Point) sowie VLAN, Geschwindigkeit, PoE und seit wann kein Link besteht
- Topologie: Auswahl „Zentrum“ – welcher Switch in der Mitte steht (pro Standort gemerkt)

### Geändert

- Topologie neu als Sterntopologie: Core-Switch in der Mitte, die übrigen Switches ringförmig darum, Endgeräte und andere LLDP-Nachbarn fächern um ihren Switch auf; das Bild wird berechnet statt simuliert – es ist schnell und sieht nach jedem Neuladen gleich aus
- Topologie: deutlich mehr Abstand, mehrere Links zwischen zwei Switches (LAG) als eine dickere Linie, Portnamen erst beim Hineinzoomen; beim Überfahren eines Switches werden seine Verbindungen hervorgehoben und der Rest ausgeblendet

### Behoben

- Berichte: die Seite blieb komplett leer, wenn der Bericht nicht geladen werden konnte; jetzt mit Ladeanzeige, Fehlermeldung und „Erneut versuchen“

## [0.7.1] - 2026-11-10

### Geändert

- Seitenleiste einklappen per Pfeil rechts neben dem Logo (statt unten in der Leiste)
- Scrollbalken der Seitenleiste schmal und dunkel, passend zum Menü

### Behoben

- Dark Mode: aufgeklappte Auswahllisten waren weiß auf weiß; Listen, Scrollbalken und andere Bedienelemente des Browsers folgen jetzt dem Farbschema

### Entfernt

- Eigene Anzeigegröße wieder entfernt; die Darstellung folgt wieder nur der Windows-Skalierung bzw. dem Browser-Zoom (Strg + / Strg −)

## [0.7.0] - 2026-11-10

### Hinzugefügt

- Eigene Anzeigegröße: oben rechts mit − / + zwischen 75 % und 150 % einstellen, Klick auf die Prozentzahl setzt auf 100 % zurück; gilt zusätzlich zur Windows-Skalierung und wird pro Browser gespeichert

## [0.6.2] - 2026-11-10

### Behoben

- Switchports: auf kleineren Bildschirmen bzw. mit Windows-Skalierung (z. B. 150 %) passten 48/56-Port-Switches nicht in die Breite; die Ports werden dort jetzt etwas kleiner dargestellt

## [0.6.1] - 2026-11-10

### Geändert

- Switchports: statt der Auswahl „sofort“ gibt es neben „Frei, wenn unbenutzt seit“ einen Haken „Live-Zustand“ – dann gilt jeder Port ohne Link als frei

## [0.6.0] - 2026-11-10

### Hinzugefügt

- Switchports: Frontansicht aller Switches wie am Gerät – ungerade Ports oben, gerade unten, Uplink-/SFP-Ports als eigener Block, Stack-Einheiten untereinander; Farben für frei, Link aktiv, Uplink, kein Link und deaktiviert, PoE-Punkt, Details beim Überfahren, Klick öffnet den Port

### Geändert

- „Freie Ports“ ist in der Switchport-Ansicht aufgegangen: freie Ports sind dort grün markiert, mit denselben Filtern (Gebäude/Raum, unbenutzt seit, PoE, deaktivierte Ports) und optional nur Switches mit freien Ports
- Tabellenköpfe bleiben beim Scrollen sichtbar; lange Tabellen scrollen innerhalb ihrer Karte

## [0.5.0] - 2026-11-09

### Hinzugefügt

- Konfigurationsregeln: Regeln wie „NTP-Server gesetzt“ oder „kein Telnet“ (regulärer Ausdruck, „muss enthalten“ / „darf nicht enthalten“, optional nur für bestimmte Modelle) werden gegen das neueste Backup jedes Switches geprüft; Übersicht als Matrix mit den passenden Zeilen (nur für Benutzer, die Backups herunterladen dürfen)
- Freie Ports: Access-Ports ohne Link, an denen seit einer wählbaren Zeit kein Gerät war, gefiltert nach Gebäude oder Raum und optional nur PoE; Klick springt zum Port
- Port-Verlauf (aufgeklappter Port): Link up/down, Geschwindigkeitswechsel, Änderungen in cesma-ng (mit Benutzer) und direkt am Switch (mit alt/neu), dazu alle Geräte, die an diesem Port waren (MAC, Hersteller, IP/Hostname, erstmals/zuletzt gesehen); 90 Tage aufbewahrt (`CESMA_RETENTION_PORT_HISTORY_DAYS`)

## [0.4.0] - 2026-11-09

### Hinzugefügt

- Rollen und Rechte: frei definierbare Rollen mit einzelnen Rechten (Geräte verwalten, Ports ändern, VLANs verwalten, Backups starten/herunterladen/wiederherstellen, Konsole, SSH-Schlüssel übertragen, SSH-Zugang); Übersicht als Matrix unter *Systemeinstellungen → Rollen*
- Notfall-Passwort pro Benutzer: Anmeldung, wenn LDAP nicht erreichbar ist; auch per `cesma set-password <benutzer>` (legt den Benutzer bei Bedarf an)
- Fehlermeldung beim Login nennt die Ursache, wenn LDAP nicht geht (Dienstkonto abgelehnt, Zertifikat nicht vertraut, Server nicht erreichbar, Suchbasis falsch)
- SSH-Schlüssel gehören Benutzern: jeder verwaltet seine eigenen; auf die Switches kommen die Schlüssel der Benutzer mit dem Recht „SSH-Zugang“ am Standort
- SSH-Schlüssel per Knopf auf einen einzelnen Switch übertragen (Geräteseite)
- Switch umbenennen: setzt den Hostnamen auf dem Switch und den Namen in cesma-ng, mit Vorschau der Befehle
- Geräteliste: Symbol pro Switch (Hersteller, Status), IP-Adresse und DNS-Name
- Hinweise bei Geräten mit fehlenden Zugangsdaten (kein Zugangsprofil, kein SSH- oder API-Login, keine SNMP-Community) oder die nicht erreichbar sind, mit der Fehlermeldung und was zu tun ist
- Ports: Bereich mit Shift+Klick auswählen, Auswahl-Leiste mit allen gewählten Ports
- VLANs am Port: pro VLAN „Aus / Untagged / Tagged“ wählen, Suche, Markierung geänderter Zeilen; bei mehreren Ports bleiben unterschiedliche Einstellungen („gemischt“) unangetastet
- Port-Profile: Tagged-VLANs mit Vorschlägen beim Tippen und Anzeige der VLAN-Namen; Bereiche wie 100-105
- Klick auf den Ort eines Clients (und Treffer der globalen Suche) springt direkt zum Port und hebt ihn hervor
- Link „Port-Profile verwalten“ im Port-Dialog

### Geändert

- Aufträge und SSH-Schlüssel stehen unter *Systemeinstellungen* (vorher *Verwaltung*)
- Die bisherigen Rollen heißen „Lesen“ und „Administrator“ und sind bearbeitbar; bestehende Rechte bleiben erhalten
- SSH-Schlüssel aus cesma-on-premise haben keinen Besitzer und kommen weiter auf alle Switches

### Behoben

- Docker: eigene Ports für die Oberfläche (`CESMA_HTTP_PORT`, `CESMA_HTTPS_PORT`); die Weiterleitung von HTTP auf HTTPS nutzt jetzt den eingestellten Port statt immer 443
- Docker: Aufruf per IP-Adresse funktioniert (`CESMA_DEFAULT_SNI`), vorher brach der Verbindungsaufbau mit einem SSL-Fehler ab
- Topologie blieb weiß: die Zeichenfläche hatte die Höhe 0

## [0.3.0] - 2026-11-09

### Hinzugefügt

- Seitenleiste lässt sich einklappen (merkt sich die Einstellung)
- Geräteseite mit Reitern: Ports (mit VLANs, PoE, Nachbar, MACs pro Port), VLANs, MAC-Adressen mit IP, LLDP-Nachbarn, Abfragestatus
- Knopf „Jetzt abfragen“ auf der Geräteseite
- Benachrichtigungen mit Glocke und Zähler in der Kopfzeile, einzeln oder alle als erledigt markieren
- Knopf „Erkennen“ beim Anlegen eines Geräts: Modell wird per SNMP ermittelt
- Uplinks werden automatisch erkannt (LAG, LLDP-Nachbar ist ein Switch, viele getaggte VLANs)
- Clients: Suche nach MAC (jedes Format, auch Teilstücke), IP, Hostname, VLAN, Switch oder Port; Ort ist immer der Access-Port, nie ein Uplink
- Client-Verlauf: erstmals und zuletzt gesehen, auch nachdem ein Gerät verschwunden ist (Aufbewahrung 8 Wochen)
- Hersteller der MAC-Adressen aus der IEEE-Liste (wöchentlich aktualisiert), Hostnamen per Reverse-DNS
- MAC-Typen mit Symbol (z. B. Telefon, Drucker) und SNMP-Gateways als Quelle für IP-Adressen
- Globale Suche mit Strg+K oder „/“: Geräte, Port-Beschreibungen, Clients und VLANs
- Ports ändern (Beschreibung, aktiv/deaktiviert, untagged/tagged VLANs) mit Vorschau der exakten Befehle vor dem Ausführen; mehrere Ports gleichzeitig
- Warnungen in der Vorschau: Uplink betroffen, Uplink abschalten (rot), VLAN existiert nicht auf dem Switch
- Port-Profile: benannte Vorlagen (z. B. „Büro: untagged 10, tagged 20“) mit einem Klick auf Ports anwenden
- Soll-VLANs pro Standort mit Anzeige „auf X von Y Switches“, Übernahme der vorhandenen VLANs von den Switches
- VLAN-Abgleich mit Vorschau pro Switch, optional überzählige VLANs löschen (nie VLAN 1, Warnung wenn noch in Benutzung)
- Schreiben für alle vier Modelle: Dell N1500 und OS10 per SSH-CLI, HP/Aruba 2530 und Aruba CX per REST-API (vorher: Dell OS10 nur lesend)
- Backups: täglich automatisch, „Jetzt sichern“, Download, Vergleich mit der vorherigen Version, Kennzeichnung „geändert“; die neuesten 5 pro Gerät bleiben immer erhalten
- Wöchentlicher Backup-Bericht per Mail
- SSH-Schlüssel verwalten und auf Switches übertragen (mindestens zwei Schlüssel)
- Aufträge (VLAN-Abgleich, Backup, SSH-Schlüssel) laufen im Hintergrund mit Fortschritt und Protokoll
- Zugangsprofil: HTTP oder HTTPS für die REST-API wählbar
- Simulationsmodus für Entwicklung und Demo: Geräte aus Mitschnitten, Änderungen werden nur angezeigt, nie gesendet
- Topologie: Karte der Switch-Verbindungen aus LLDP mit Portnamen und Geschwindigkeit, ausgefallene Verbindungen rot, optional weitere LLDP-Nachbarn (APs, Telefone); Klick öffnet das Gerät
- VLAN-Abgleich optional mit „VLANs auch auf Uplinks taggen“ (fügt nur hinzu, entfernt nie)
- Portstatistik: Datenverkehr, Spitze, Auslastung und Fehler pro Port (24 h) für alle Modelle per SNMP, 14 Tage aufbewahrt
- SSO über einen Reverse-Proxy (z. B. Authentik) per HTTP-Header; nur von vertrauenswürdigen Proxy-Adressen, Benutzer wird zusätzlich im LDAP geprüft
- Docker Compose: eigener Container für den Hintergrunddienst
- Konsole auf der Geräteseite: nur lesende Befehle (show, ping, traceroute) mit Schnellbefehlen pro Modell und Verlauf; jeder Befehl im Protokoll
- Automatische Erkennung neuer Switches über die ARP-Tabellen (Hersteller Dell/HP/Aruba, Modell per SNMP geprüft) und manuelle Netzsuche für einen IP-Bereich; Funde erscheinen als „Unbestätigt“ und lassen sich übernehmen oder verwerfen (verworfene werden nicht erneut gefunden)
- Ping-Sweep für VLANs mit „Scannen“, damit Router die Clients lernen
- Berichte: Firmware-Stände, freie Ports pro Switch, PoE-Nutzung, Ports mit Fehlern, Geräte ohne aktuelles Backup
- Backup wiederherstellen (HP/Aruba 2530 und Aruba CX), Bestätigung durch Eingabe des Gerätenamens
- Datenübernahme aus cesma-on-premise: `cesma import-legacy` (Standorte, Gebäude, Räume, Geräte mit Zugangsdaten, VLANs, MAC-Typen, SNMP-Gateways, SSH-Schlüssel, optional Backups)

### Geändert

- Neue Switches bekommen das Zugangsprofil des Switches, der sie gemeldet hat (vorher: Passwort „public“)

### Sicherheit

- Backup-Download nur für Standort-Administratoren (Backups enthalten Geheimnisse der Switches)
- Rechte werden bei Hintergrund-Aufträgen beim Ausführen erneut geprüft

### Geändert

- Versionierung nach Semantic Versioning, Changelog nach Keep a Changelog

## [0.2.0] - 2026-11-09

### Hinzugefügt

- Switch-Treiber für Dell N1500, Dell OS10, HP/Aruba 2530 und Aruba CX (SNMP)
- Automatische Modellerkennung über die sysObjectID
- Hintergrunddienst fragt Ports, VLANs, MAC-Tabelle, ARP und LLDP-Nachbarn ab
- Benachrichtigungen: Gerät nicht erreichbar, wieder erreichbar, Neustart, Uplink down/up, Geschwindigkeitswechsel
- Versionsanzeige im Menü und Neuigkeiten-Fenster nach Updates
- Logo von cesma-on-premise

### Geändert

- Neue Oberfläche im Tailwind-Stil

## [0.1.0] - 2026-11-09

### Hinzugefügt

- Anmeldung über Active Directory (LDAP), Rollen und Rechte pro Standort
- Standorte, Gebäude, Räume und Geräte verwalten
- Zugangsprofile mit verschlüsselt gespeicherten Zugangsdaten
- Audit-Log mit alten und neuen Werten
- Deutsch/Englisch, Hell-/Dunkelmodus

[Unreleased]: https://github.com/bluecraank/cesma-ng/compare/v0.5.0...HEAD
[0.5.0]: https://github.com/bluecraank/cesma-ng/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/bluecraank/cesma-ng/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/bluecraank/cesma-ng/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/bluecraank/cesma-ng/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/bluecraank/cesma-ng/releases/tag/v0.1.0
