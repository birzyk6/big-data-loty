# Konsultacje GL02 · 19 listopada 2026

**Aleksander Homa i Bartosz Irzyk** są wpisani w wierszu 17 arkusza grupy drugiej. Zgłoszony zbiór to Data Expo 2009. Przy nazwiskach pola konsultacji i oddania są puste. Kurs oznacza 19 listopada jako konsultacje obowiązkowe. Sekcja nie podaje godziny dla tej pary ani wymaganej listy materiałów. Jeśli prowadząca ustaliła godzinę ustnie lub w Teams, obowiązuje to ustalenie.

**Proponowany pokaz (około 5 minut)**

1. **Pytanie i dane.** Jak zmieniały się opóźnienia i odwołania lotów w USA? Pokaż DOI i pomiar wielkości danych w HDFS. W analizie jest dziesięć roczników, 5 694 075 132 bajty CSV, 57 543 862 loty.
2. **Przetwarzanie.** Pokaż katalog w HDFS oraz jeden rekord wejściowy. W mapperze wskaż przypadki odwołania, przekierowania i braku pomiaru. W reducerze pokaż, że udział liczymy po zsumowaniu liczników. Do demonstracji na żywo można użyć pliku z 1987 r., który zawiera trzy miesiące. Pokaz uruchamia się poleceniem `uv run examples/demo.py` po przygotowaniu danych według README.
3. **Wynik.** Otwórz wykres i tabelę. We wrześniu 2001 r. odwołano 99 324 z 490 698 lotów (20,24%). Udział spóźnionych przylotów wyniósł 14,87% wśród 389 988 przylotów z pomiarem. Te dwie liczby opisują różne zdarzenia.
4. **Bazy.** Pokaż ten sam miesiąc w lokalnym MongoDB i Atlas. Pokaż definicję ArrDel15 pobraną z HTML. Powtórz publikację i wskaż zero nowo dodanych dokumentów.
5. **Ustalenia z prowadzącą.** Potwierdźcie godzinę prezentacji, akceptację instrukcji pobrania danych w miejsce przesyłania 5,69 GB oraz to, czy wymaga pokazu na kilku węzłach. Przygotowana demonstracja wykorzystuje Hadoop Streaming i jednowęzłowy HDFS.

**Na oddanie.** Kod, dane lub instrukcja pobrania oraz obszerne sprawozdanie po polsku. Na 5,0 należy zademonstrować działanie aplikacji, Hadoop i wyniki. Zadanie GL02 zamyka się 26 listopada o 23:59. Zasady projektu wykluczają przyjęcie po terminie. Przed oddaniem obie osoby powinny umieć uruchomić projekt, wyjaśnić reguły liczenia i przejrzeć sprawozdanie.

[Arkusz GL02](https://delta.pk.edu.pl/mod/url/view.php?id=235738) · [Konsultacje](https://delta.pk.edu.pl/course/section.php?id=32897) · [Zasady projektu](https://delta.pk.edu.pl/mod/resource/view.php?id=236369) · [Regulamin](https://delta.pk.edu.pl/mod/resource/view.php?id=236342) · [Oddanie GL02](https://delta.pk.edu.pl/mod/assign/view.php?id=244934)
