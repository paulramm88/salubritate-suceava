# Salubritate Suceava

Calendare de colectare pentru gospodării, API JSON și integrare comunitară pentru Home Assistant. [Caută programul după comună, oraș, sat sau stradă](https://paulramm88.github.io/salubritate-suceava/).

**Acoperire la 16 decembrie 2026** · [Directorul județean](https://paulramm88.github.io/salubritate-suceava/v1/coverage.json) cuprinde 114 comune, orașe și municipii. 83 au cel puțin un program publicat, inclusiv estimări, cu 585 de selecții în total. Pentru alte 31, Home Assistant poate calcula un calendar privat din datele introduse local. Acoperirea poate fi parțială pe străzi sau pe tipuri de deșeuri.

| Operator | Cu program publicat | Numai configurare manuală |
|---|---:|---:|
| Ritmic | 30 | 0 |
| Diasil Service | 30 | 0 |
| Rotmac-Eco | 7 | 0 |
| Fritehnic | 13 | 24 |
| Mitrofan | 3 | 7 |

[Sursele și rezultatele pentru cele 42 de localități verificate](SURSE.md) includ 11 programe noi. La Broșteni, Grămești, Panaci și Straja, ridicările viitoare sunt estimate din grafice anterioare.

## Instalare prin Marketplace

În Home Assistant 2026.11 sau mai nou, folosește un cont de administrator.

1. [Deschide Salubritate Suceava în Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=paulramm88&repository=salubritate-suceava&category=integration). Dacă ți se cere, conectează contul GitHub și confirmă adăugarea depozitului.
2. Apasă **Instalează**, verifică versiunea și confirmă cu **Instalează**. Repornește Home Assistant doar dacă ți se solicită.
3. Alege comuna sau orașul, apoi satul, strada, zona sau ziua de colectare, după caz. Pentru o localitate marcată „manual”, introdu programul cunoscut.

Dacă linkul nu se deschide, mergi la **Configurare → Marketplace** și caută **Salubritate Suceava**. Dacă nu apare, apasă **Adaugă prin link**, introdu `https://github.com/paulramm88/salubritate-suceava` și apasă **Adaugă**. Alege **Integrare** dacă ți se cere, apoi deschide **Salubritate Suceava** și continuă de la pasul 2.

Dacă formularul nu apare după instalare sau vrei să adaugi altă zonă, mergi la **Configurare → Dispozitive și servicii → Adaugă integrare** și caută **Salubritate Suceava**.

**Trecerea de la versiunea 1.2.x din proiectul [Ritmic Suceava](https://github.com/paulramm88/ritmic-suceava), numit anterior `ritmic-veresti`** · Proiectul județean se instalează separat. Prima lui versiune este 1.0.0, cu domeniul `salubritate_suceava`. Pentru o zonă Ritmic poți păstra integrarea existentă și o poți actualiza la 2.0.1 sau mai recentă pentru noua adresă a API-ului. Pentru alt operator, notează configurația veche, inclusiv datele introduse manual. Adaugă aici aceeași zonă și actualizează automatizările cu noile entități. După verificare, dezactivează vechea intrare pentru a evita notificările duble. Nu se transferă automat intrările sau istoricul.

**Abonamente ICS și API** · Pentru traseele preluate din proiectul inițial înlocuiește în adresă `/ritmic-veresti/v1/` cu `/salubritate-suceava/v1/`. Numele fișierului rămâne același. Dacă folosești exclusiv Ritmic, adresa de bază este acum [ritmic-suceava/v1](https://paulramm88.github.io/ritmic-suceava/v1/index.json).

**Program manual** · Pentru o localitate marcată „manual”, introdu o dată reală de ridicare a deșeurilor reziduale și intervalul în zile (7, 14, 21 sau 28). Pentru hârtie, plastic/metal și sticlă completează doar datele cunoscute. Un interval de 28 de zile diferă de o lună calendaristică. După configurare, programul se calculează local și nu se publică. Dacă se schimbă traseul, elimină intrarea manuală și adaugă noul program. Verifică apoi automatizările care foloseau intrarea veche.

Primești calendarul ridicărilor de la poartă, un senzor pentru următoarea ridicare și senzori de dată pentru fracțiile cunoscute în zona aleasă. Atributul `pubele` indică recipientele din ziua respectivă. Punctele pentru sticlă sunt separate de calendarul de la poartă. Ziua de azi rămâne vizibilă până la miezul nopții în România.

Pentru un memento la ora 19 în seara dinainte, creează o automatizare cu declanșatorul **Calendar**, selectează calendarul „Colectare la poartă” și setează declanșarea cu 5 ore înainte de început. Folosește fusul Europe/Bucharest, alege acțiunea de notificare pentru telefonul tău și introdu mesajul `Mâine se ridică {{ trigger.calendar_event.summary }}.`

## Surse și limite

[Verificarea documentelor ADI și a hotărârilor locale](VERIFICARE-ADI.md) explică ce lipsește pentru programele automate ale celor 31 de comune și indică sursa pentru fiecare.

| Zonă | Program disponibil |
|---|---|
| [Lotul 2 Moara · grafic Ritmic](https://esitreabata.ro/estt2/wp-content/uploads/2025/05/GraficColectare_DeseuriMunicipale.pdf) | Reziduale, hârtie/carton și plastic/metal. Calendarul comun al unei comune se aplică și satelor sale. Salcea, Ipotești, Șcheia și Verești au selecții separate. |
| [Comuna Verești · graficul primăriei](https://comunaveresti.ro/wp-content/uploads/2026/03/27_Grafic_UATVeresti_Colectare_Deseuri.pdf) | Reziduale luni în Bursuceni și Corocăiești, miercuri în Verești și Hancea (confirmare locală pentru Hancea). În toate cele patru sate, reciclabile marți în săptămânile impare și sticlă la punct joi în săptămânile pare. |
| [Municipiul Suceava · tabel Ritmic](https://ritmic-com.ro/program-colectare-deseuri-urban-municipiul-suceava/) | 101 străzi și repere distincte pentru case. Ambele coloane indică fracția umedă. [Graficul PDF](https://ritmic-com.ro/wp-content/uploads/2021/12/Program-colectare-deseuri-urban-Municipiul-Suceava.xlsx-Sheet3.pdf) datează din 2021. Confirmă ziua cu operatorul înainte de a te baza pe ea. |
| Sticlă la punct | Calendar separat dacă există date, inclusiv pentru Verești, [Salcea](https://primariasalcea.ro/media/2025%20-%20Anunturi/03_Grafic%20UAT%20Salcea%20-%20ridicare%20de%C8%99euri.pdf) și [Liteni](https://primaria-liteni.ro/wp-content/uploads/2025/05/Grafic-colectare-deseuri.pdf). |
| [Rotmac-Eco](https://rotmac.ro/program-colectare/) | Cinci zone în Rădăuți, trei în Marginea și programe pentru Brodina, Horodnic de Sus, Putna, Sucevița și Volovăț. Alternanța de două săptămâni pornește de la 1 iunie. Zilele libere sunt cele afișate la verificare. |
| [Mitrofan](https://www.monitorulsv.ro/comunicat-de-presa_d68093/) | [Vicovu de Sus](https://suceava-smartpress.ro/modificari-in-programul-de-colectare-a-deseurilor-la-vicovu-de-sus/) are patru zone pentru gospodării. La Bilca sticla se ridică la poartă. La Straja se estimează doar ziua pentru menajer. |
| [Diasil Service](https://esitreabata.ro/grafic-de-colectare/) | [Fălticeni](https://www.falticeni.ro/cereri-formulare-tipizate/) și [Gura Humorului](https://primariagurahumorului.ro/wp-content/uploads/2026/03/Deseuri-reziduale.pdf) au grafice pe străzi. Pentru celelalte 28 de localități sunt incluse rezidualele, cu selecție pe zi de traseu dacă este necesar. Verifică la operator că traseul trece pe strada ta. |
| [Fritehnic](https://servicii.fritehnic.ro/colectare-deseuri/) | [Câmpulung Moldovenesc](https://campulungmoldovenesc.ro/actualitate/2026-anunturi-salubrizarecolectarea-separat%C4%83-a-de%C8%99eurilor), [Vatra Dornei](https://primariavatradornei.ro/wp-content/uploads/2025/07/GRAFIC-DE-COLECTARE-DESEURI-%E2%80%93-MUNICIPIUL-VATRA-DORNEI.pdf), [Pojorâta](https://primariapojorata.ro/files/actualitateImagini/grafic-colectare-deseuri-decembrie-2026-pojorata.pdf) și [Dorna Candrenilor](https://primaria-dornacandrenilor.ro/wp-content/uploads/2026/11/GRAFIC-DE-COLECTARE-DES%CC%A6EURI-%E2%80%93-COMUNA-DORNA-CANDRENILOR-LUNA-DECEMBRIE.pdf). La Pojorâta, intervalul de 14 zile continuă după decembrie pe baza frecvenței anunțate. La Dorna Candrenilor, doar rezidualele au recurență săptămânală explicită. |

Pentru Fritehnic sunt disponibile și Broșteni, Calafindești, Fundu Moldovei, Grămești, Grănicești, Milișăuți, Moldovița, Panaci și Siret. [Vezi sursele și limitele fiecărui program](SURSE.md).

Sunt excluse platformele de blocuri, firmele și campaniile speciale. Lotul 2 folosește săptămâna ISO. Verifică separat anunțurile operatorului pentru sărbători și mutări temporare. Când graficul indică mai multe zile pe aceeași stradă, selectează doar ziua pentru tronsonul tău. Fracțiile cu repartizare ambiguă pot lipsi.

Pentru completarea programelor lipsă, poți adăuga în [Issues](https://github.com/paulramm88/salubritate-suceava/issues) un link public al primăriei sau al operatorului cu data intrării în vigoare, traseul, tipurile de deșeuri și frecvențele. Pentru colectarea la 14 zile este utilă o dată exactă de referință. Evită documentele cu date personale.

## Abonare la calendare ICS

Din [pagina programelor](https://paulramm88.github.io/salubritate-suceava/) copiază adresa calendarului dorit. În Home Assistant mergi la **Configurare → Dispozitive și servicii → Adaugă integrare → Remote Calendar**. [Remote Calendar](https://www.home-assistant.io/integrations/remote_calendar/) verifică implicit calendarul o dată la 24 de ore.

## API v1

[Directorul județean](https://paulramm88.github.io/salubritate-suceava/v1/coverage.json) indică `operator`, `lot`, `status` și lista de identificatori `routes`. Folosește doar traseele cu `status=published` pentru notificări. Pentru `historical`, ziua rezidualelor din iunie 2025 este un reper istoric (1 pentru luni, 7 pentru duminică, valoare nulă dacă lipsesc detalii). Pentru `pending` se cunoaște operatorul. Aceste două categorii nu generează alerte publice.

[Catalogul JSON](https://paulramm88.github.io/salubritate-suceava/v1/index.json) conține identificatorul `id`, numele, unitatea administrativă `uat`, recipientele și sursele fiecărei selecții. Toate adresele acceptă GET fără autentificare.

| Resursă | Exemplu |
|---|---|
| Calendar Mitrofan pentru zona Laura | [v1/vicovu-de-sus-laura.ics](https://paulramm88.github.io/salubritate-suceava/v1/vicovu-de-sus-laura.ics) |
| Zona 1 din Rădăuți, cu lista străzilor | [v1/radauti-zona-1.json](https://paulramm88.github.io/salubritate-suceava/v1/radauti-zona-1.json) |
| Program pe 120 de zile | [v1/mihoveni.json](https://paulramm88.github.io/salubritate-suceava/v1/mihoveni.json) |
| Evenimente de o zi întreagă la poartă | [v1/prelipca.ics](https://paulramm88.github.io/salubritate-suceava/v1/prelipca.ics) |
| Calendar la punct dacă există `point_source` | [v1/liteni-punct.ics](https://paulramm88.github.io/salubritate-suceava/v1/liteni-punct.ics) |
| Stradă din municipiul Suceava | [v1/suceava-depoului.json](https://paulramm88.github.io/salubritate-suceava/v1/suceava-depoului.json) |
| Programul inițial Verești | [v1/veresti.json](https://paulramm88.github.io/salubritate-suceava/v1/veresti.json) |

- `generated_at` este momentul generării în UTC. `through` este ultima zi acoperită, inclusiv.
- `pickups` conține datele ordonate. Filtrează după ziua locală curentă și după `scope` (`door` sau `point`).
- `bins` conține codurile din `labels`. Două pubele pot fi ridicate împreună. `wet` reprezintă fracția umedă din municipiu.
- Pentru graficele cu `published_through`, această dată delimitează perioada publicată. O ridicare calculată ulterior are `projected: true` și apare cu „(estimare)” în calendar. Senzorul următoarei ridicări are atributul `estimare`. Absența câmpului `projected` nu garantează că operatorul a reconfirmat data.
- `change` poate fi `move`, `extra` sau `null`. Data este cea efectivă.

## Actualizare și verificare

GitHub Actions regenerează la șase ore cele 585 de programe. Pentru cele 143 de trasee Ritmic, modifică [regulile și excepțiile din ritmic-suceava](https://github.com/paulramm88/ritmic-suceava/blob/main/county.py) sau [repartizarea străzilor](https://github.com/paulramm88/ritmic-suceava/blob/main/streets.json). Restul de 442 de trasee se gestionează aici, prin [regulile celorlalți operatori](operators.py) și datele locale.

La fiecare rulare pe `main`, fluxul **Publicare program** citește [regulile publicate de Ritmic](https://paulramm88.github.io/ritmic-suceava/v1/ritmic-rules.json). Sincronizarea include zilele, săptămânile pare sau impare, sticla, străzile și ridicările mutate, anulate ori suplimentare. Dacă programul s-a schimbat și trece testele, fluxul actualizează [copia locală](ritmic.json) și publică programul județean în aceeași rulare. Evită editarea manuală a copiei. Pentru preluare imediat după publicarea Ritmic, pornește **Actions → Publicare program → Run workflow** pe `main`.

Dacă sursa este indisponibilă sau datele noi nu trec verificările, fluxul afișează un avertisment și folosește ultima copie validată. Schimbările de acoperire (de exemplu adăugarea sau eliminarea unor trasee) necesită verificare manuală. Generarea locală funcționează offline după instalarea dependențelor. Aplicația Verești se administrează separat.

Anunțurile și fotografiile de pe Facebook se verifică manual. Separat, fluxul **Verificare grafice Ritmic** compară zilnic PDF-ul lotului 2 și tabelul municipal cu regulile salvate. Diferențele sau indisponibilitatea surselor semnalează o eroare în Actions și necesită verificare manuală. Generarea unui fișier nou nu confirmă că operatorul a actualizat graficul.

Home Assistant verifică fișierul zonei o dată pe oră. Dacă fișierul este mai vechi de 48 de ore, entitățile devin indisponibile la verificare. [GitHub poate opri rulările programate după 60 de zile de inactivitate](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). În acest caz, administratorul reactivează fluxurile din Actions.

Pentru dezvoltare, cu Python 3.14 într-un mediu virtual, rulează `python -m pip install -r requirements.txt pypdf==7.4.0`, `python -m unittest test_generate test_sync`, `python audit_sources.py` și `python generate.py`. Directorul `public/` conține fișierele pentru GitHub Pages.

Codul este distribuit sub [licența MIT](LICENSE). Proiect independent de operator și de primării.
