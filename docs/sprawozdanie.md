Big Data · Projekt 1 · Politechnika Krakowska · GL02

# Punktualność lotów w USA

**Analiza miesięczna w latach 1995–2004**  
Aleksander Homa i Bartosz Irzyk · listopad 2026

Opóźnienie i odwołanie opisują dwa różne rodzaje zakłóceń. Sam czas przylotu mówi coś tylko o lotach, które dotarły do celu i dla których zapisano pomiar. Dlatego zestawiliśmy trzy miary: średnią różnicę między czasem rzeczywistym i planowanym, udział przylotów opóźnionych o co najmniej kwadrans oraz odsetek odwołań wśród wszystkich zaplanowanych lotów.

| Zakres analizy | Wartość |
|---|---:|
| Okres | styczeń 1995 – grudzień 2004 |
| Rozpakowane pliki CSV w HDFS | 5 694 075 132 B |
| Liczba zaplanowanych lotów | 57 543 862 |
| Przyloty z pomiarem opóźnienia | 56 089 686 |
| Liczba miesięcznych wyników | 120 |

Wśród przylotów z pomiarem **20,28%** miało opóźnienie co najmniej 15 minut. W całym okresie odwołano **2,31%** zaplanowanych lotów. Największy miesięczny odsetek odwołań wystąpił we wrześniu 2001 roku (20,24%). Największy udział spóźnionych przylotów odnotowano w innym miesiącu, w grudniu 2000 roku (33,06%).

### Źródło i zakres

Projekt wykorzystuje zbiór *Data Expo 2009: Airline on time data*, udostępniony w Harvard Dataverse pod identyfikatorem DOI 10.7910/DVN/HG7NV7. Oryginał obejmuje dane lotnicze z USA od października 1987 do kwietnia 2008 r. Wybraliśmy dziesięć kolejnych pełnych lat, aby porównać te same miesiące w każdym roku. Archiwa tego wycinka zajmują 831 684 064 B. Rozmiar bez kompresji odczytano z HDFS po imporcie wszystkich dziesięciu plików.

## Dane i reguły obliczeń

Każdy wiersz CSV opisuje jeden zaplanowany lot. Pliki zawierają 29 kolumn, w tym datę, przewoźnika, numer lotu, porty wylotu i przylotu, czasy rozkładowe i rzeczywiste oraz flagi operacyjne. Aplikacja przechowuje pełne rekordy w HDFS. Do trzech analiz wystarcza pięć pól.

| Pole | Znaczenie i sposób użycia |
|---|---|
| Year, Month | Rok i miesiąc wyznaczają grupę obserwacji. |
| ArrDelay | Różnica między faktycznym a planowanym przylotem, w minutach. Wartość ujemna oznacza wcześniejszy przylot. |
| Cancelled | Wartość 1 oznacza odwołanie. Lot pozostaje w mianowniku wskaźnika odwołań. |
| Diverted | Wartość 1 oznacza przekierowanie. Taki lot nie uczestniczy w obliczeniach czasu przylotu do planowanego celu. |

**Średnie opóźnienie.** Suma wartości ArrDelay podzielona przez liczbę przylotów z pomiarem. Zachowujemy wartości ujemne, więc średnia może spaść poniżej zera. Brak wartości i zapis NA oznaczają brak pomiaru. Zastąpienie ich zerami sztucznie przesunęłoby średnią w kierunku punktualności.

**Udział spóźnionych przylotów.** Liczba przylotów z ArrDelay ≥ 15 podzielona przez liczbę przylotów z pomiarem. Próg włącznie odpowiada wskaźnikowi ArrDel15 w słowniku BTS. **Udział odwołań** to liczba odwołanych lotów podzielona przez wszystkie loty zaplanowane w tym samym okresie.

### Kontrola jakości

Aplikacja sprawdza sumę kontrolną pobranego archiwum, schemat nagłówka, liczbę pól, zakres dat i dopuszczalne wartości flag. Napotkanie uszkodzonego wiersza przerywa zadanie. Wiersz z poprawnymi flagami i brakującym opóźnieniem pozostaje w liczniku lotów. Kontrola bilansu daje 57 543 862 = 1 330 081 odwołanych + 124 094 przekierowane + 56 089 686 z pomiarem + 1 bez pomiaru. Ten ostatni przypadek przypada na kwiecień 2003 r.

## Od pobrania do zapisu wyników

1. **Pobranie.** Moduł dataverse.py odczytuje katalog plików z API Harvard Dataverse i wybiera żądane roczniki. Pobiera archiwum do pliku tymczasowego i porównuje jego MD5 z wartością wydawcy. Dopiero zgodna suma pozwala zapisać plik docelowy.
2. **HDFS.** Moduł cluster.py rozpakowuje każdy rocznik strumieniowo do systemu HDFS. Nazwa docelowa zawiera skrót SHA-256 archiwum. Dzięki temu kolejne uruchomienie rozpoznaje wcześniej załadowaną wersję. Lokalne archiwa i bloki HDFS pełnią różne funkcje: pierwsze umożliwiają ponowienie importu, a drugie stanowią wejście obliczeń.
3. **MapReduce.** Hadoop Streaming uruchamia mapper.py dla każdej części wejścia. Parser sprawdza układ pól, zakres dat i flagi lotu. Mapper gromadzi siedem liczników na miesiąc, w tym sumę minut, i przekazuje sumy częściowe. Hadoop grupuje je według klucza rok–miesiąc. Reducer sprawdza bilans rekordu częściowego, sumuje liczniki i dopiero wtedy dzieli przez odpowiedni mianownik. Średnia z bloku o małej liczbie lotów nie uzyskuje przez to takiej samej wagi jak średnia z dużego bloku. Każde zadanie otrzymuje odrębny katalog wyjściowy.
4. **Web scraping.** Moduł bts.py pobiera stronę HTML Bureau of Transportation Statistics z opisami pól. Z wierszy tabeli odczytuje nazwę i definicję ArrDelay, ArrDel15, Cancelled i Diverted. Sprawdza obecność wszystkich czterech definicji. MongoDB przechowuje także adres strony, co pozwala sprawdzić pochodzenie opisu.
5. **Publikacja.** Lokalny MongoDB Community i darmowy MongoDB Atlas M0 otrzymują te same dokumenty. Kolekcja miesiace ma klucz postaci 2001-09, a slownik_bts wykorzystuje nazwę pola. Operacja replace z opcją upsert zastępuje istniejący dokument przy kolejnym imporcie. Uwierzytelnienie i TLS są wymagane przy połączeniach aplikacji. Lokalnie aplikacja weryfikuje certyfikat własnego urzędu CA, a w Atlas korzysta z certyfikatu serwera chmurowego.

### Środowisko pomiarowe

Uruchomienie wykorzystuje jednowęzłowy HDFS z jednym NameNode i jednym DataNode, replikację równą 1 oraz Hadoop 3.4.2 z wykonawcą LocalJobRunner. Zadanie wykonało 45 map i jedną redukcję. Do mapperów trafiły 57 543 872 wiersze, w tym 10 nagłówków. Wysłały 155 rekordów częściowych. Redukcja zwróciła 120 miesięcy. Konfiguracja pozwala pokazać podział wejścia i grupowanie bez utrzymywania klastra wielomaszynowego.

## Wyniki i interpretacja

![Miesięczne wskaźniki dla lotów w latach 1995–2004](../results/punctuality.png)

**Grudzień 2000 r.** miał największy udział spóźnień (33,06%). Najwyższa średnia, 16,40 min, przypada jednak na czerwiec 2000 r. Pierwsza miara odpowiada na pytanie o częstość przekroczenia progu, druga zależy również od długości poszczególnych opóźnień.

**Wrzesień 2001 r.** przyniósł 99 324 odwołania na 490 698 zaplanowanych lotów (20,24%). Z 389 988 przylotów z pomiarem 57 997 przekroczyło próg lub osiągnęło dokładnie 15 minut (14,87%). Sam wskaźnik spóźnień nie oddałby skali zakłócenia. Dane zagregowane miesięcznie nie pozwalają przypisać przyczyny pojedynczemu odwołaniu.

**Wrzesień 2002 r.** miał najniższy udział spóźnień (11,18%) i najniższą średnią (−1,40 min). Wcześniejsze przyloty zrównoważyły dodatnie opóźnienia w średniej, choć część lotów dotarła przynajmniej kwadrans po czasie.

## Uruchomienie i demonstracja

Po przygotowaniu środowiska opisanego w README uruchamia się lokalny HDFS oraz MongoDB poleceniem docker compose up -d --wait. Polecenia poniżej odtwarzają główne obliczenia. Publikacja do Atlas wymaga ustawienia ATLAS_URI w środowisku lub w pliku .env dla aktywnego klastra.

```
uv run flights download {1995..2004}
uv run flights process data/{1995..2004}.csv.bz2 --output wynik.csv
uv run flights publish local wynik.csv
uv run flights publish atlas wynik.csv
uv run flights plot wynik.csv wykres.png
```

W Atlas Data Explorer lub MongoDB Compass filtr **{"rok": 2001, "miesiac": 9}** w kolekcji miesiace zwraca rekord wykorzystany do interpretacji września 2001 r. Filtr **{"_id": "ArrDel15"}** w kolekcji slownik_bts pokazuje definicję progu wraz z adresem BTS. Repozytorium zawiera pełny CSV do porównania po ponownym uruchomieniu.

### Sprawdzenie powtarzalności

Powtórne zadanie Hadoop odtworzyło ten sam CSV. Niezależny moduł analysis.py odczytał wszystkie roczniki według nazw kolumn i odtworzył każdą wartość w 120 wierszach wynikowych. Z obu baz odczytano i sprawdzono wszystkie 120 dokumentów miesięcznych dla lat 1995–2004 oraz cztery definicje. Druga publikacja do każdego celu dopasowała 120 miesięcy i dodała zero nowych dokumentów. Osobny plik monthly_1987.csv pokazuje krótszą próbę za październik–grudzień 1987 r. Próba nie wchodzi do podanych wyżej wyników dziesięcioletnich.

### Ograniczenia

Analiza dotyczy lotów raportowanych w wybranym okresie. Zmienny udział lotnisk, przewoźników i tras może wpływać na porównania między miesiącami. Wartości procentowe dla kilku miesięcy należy wyznaczać z sum liczników. Średnia arytmetyczna gotowych procentów nadawałaby tę samą wagę miesiącom o różnej liczbie lotów.

### Materiały źródłowe

- [Harvard Dataverse, Data Expo 2009: Airline on time data](https://doi.org/10.7910/DVN/HG7NV7). Roczniki CSV i dokumentacja zmiennych.
- [Bureau of Transportation Statistics, Reporting Carrier On-Time Performance](https://www.transtats.bts.gov/Fields.asp?gnoyr_VQ=FGJ). Tabela HTML zawierająca definicje wskaźników.
- [Apache Hadoop 3.4.2, Single Node Setup](https://hadoop.apache.org/docs/r3.4.2/hadoop-project-dist/hadoop-common/SingleCluster.html) i [Hadoop Streaming](https://hadoop.apache.org/docs/r3.4.2/hadoop-streaming/HadoopStreaming.html). Konfiguracja i wykonanie zadania.
- [MongoDB Atlas, Free Cluster Limits](https://www.mongodb.com/docs/atlas/reference/free-shared-limitations/). Zakres możliwości bezpłatnego klastra.
