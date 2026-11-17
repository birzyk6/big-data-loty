# Punktualność lotów w USA w latach 1995–2004

Projekt 1 z Big Data, Politechnika Krakowska, GL02. Zespół tworzą Aleksander Homa i Bartosz Irzyk.

**Do przejrzenia:** [sprawozdanie](sprawozdanie.pdf), [scenariusz konsultacji](konsultacje.md), [wykres](punktualnosc.png) i [pełna tabela miesięczna](wyniki_1995_2004.csv).

Aplikacja pobiera roczniki z Harvard Dataverse, sprawdza sumy kontrolne, rozpakowuje CSV do HDFS i uruchamia zadanie Hadoop Streaming. Wyniki i definicje pól ze strony Bureau of Transportation Statistics trafiają do lokalnego MongoDB i darmowego MongoDB Atlas. Zestaw testowy z 1987 roku służy do krótszego pokazu.

## Przygotowanie środowiska

Polecenia wykonuj w katalogu repozytorium, w Bash na macOS lub Linuksie. Potrzebujesz Pythona 3.11 lub nowszego, curl, bzip2, shasum, OpenSSL, JDK 11, binarnej dystrybucji Apache Hadoop 3.4.2 ze Streamingiem i MongoDB Community 8.0 z programem `mongod` na PATH. Na potrzeby pełnego przebiegu zarezerwuj około 12 GB wolnego miejsca. W testach użyto jednowęzłowego HDFS i wykonawcy Hadoop LocalJobRunner.

```bash
export JAVA_HOME=/sciezka/do/jdk-11
export HADOOP_HOME=/sciezka/do/hadoop-3.4.2
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
./hdfs.sh start
./mongo_lokalnie.sh
```

Katalog `.state/` przechowuje bloki HDFS, dane MongoDB, lokalne certyfikaty i hasło aplikacji. Można wybrać inny katalog, ustawiając `FLIGHTS_STATE` na ścieżkę bezwzględną przed uruchomieniem. Lokalne usługi nasłuchują na adresie pętli zwrotnej. Skrypt tworzy przy pierwszym uruchomieniu pojedynczego użytkownika z uprawnieniem `readWrite` do bazy `loty`.

## Pobranie danych i obliczenia

```bash
python pobierz.py {1995..2004}
./przetworz.sh dane/{1995..2004}.csv.bz2 > moje_wyniki.csv
diff -u wyniki_1995_2004.csv moje_wyniki.csv
python wykres.py moje_wyniki.csv moj_wykres.png
```

Pobieranie korzysta z katalogu plików DOI i sprawdza MD5 każdego archiwum zgodnie z metadanymi wydawcy. Przy poprawnej sumie omija powtórne pobranie. Hadoop zachowuje jedną kopię każdego pliku wejściowego dla danej wersji. Każde uruchomienie zadania tworzy osobny katalog wynikowy w HDFS.

Podgląd rozmiaru głównego zbioru w bajtach (dla dziesięciu roczników użytych w sprawozdaniu):

```bash
export HADOOP_CONF_DIR="${FLIGHTS_STATE:-$PWD/.state}/hdfs/conf"
"$HADOOP_HOME/bin/hdfs" dfs -du -s /loty/dane
```

Dla pokazu na jednym pliku wykonaj `python pobierz.py 1987` i przekaż `dane/1987.csv.bz2` do `przetworz.sh`. Dodatkowy rocznik zwiększy rozmiar katalogu w HDFS. Niezależna kontrola wyniku, z odczytem pól według nazw w CSV, jest dostępna przez `python analiza.py dane/1987.csv.bz2`.

## Publikacja w MongoDB

```bash
python publikuj.py local moje_wyniki.csv
# W Bash wczytaj URI użytkownika Atlas bez pokazywania go na ekranie.
read -rsp 'URI MongoDB Atlas: ' ATLAS_URI
echo
export ATLAS_URI
python publikuj.py atlas moje_wyniki.csv
unset ATLAS_URI
```

Użyj darmowego klastra M0, adresu `mongodb+srv://` i użytkownika uprawnionego do zapisu w bazie `loty`. Przy zwykłym klastrze dodaj adres IP swojego komputera do listy dostępu Atlas. Skrypt pobiera cztery definicje z tabeli HTML BTS przy każdej publikacji. Kolekcje to `loty.miesiace` (klucz `RRRR-MM`) i `loty.slownik_bts` (klucz będący nazwą pola). Powtórne publikowanie aktualizuje dokumenty o tych samych kluczach. Roczniki testowe i inne okresy mogą współistnieć.

W Atlas Data Explorer lub Compass otwórz kolekcję `miesiace`. Filtr `{"rok": 2001, "miesiac": 9}` pokazuje dane dla września 2001 r. W kolekcji `slownik_bts` filtr `{"_id": "ArrDel15"}` zwraca opis progu 15 minut i źródłowy URL.

```bash
./mongo_lokalnie.sh stop
./hdfs.sh stop
```

## Źródła

- [Data Expo 2009 — Airline on time data](https://doi.org/10.7910/DVN/HG7NV7)
- [Definicje pól BTS](https://www.transtats.bts.gov/Fields.asp?gnoyr_VQ=FGJ)
- [Jednowęzłowy Hadoop](https://hadoop.apache.org/docs/r3.4.2/hadoop-project-dist/hadoop-common/SingleCluster.html)
- [MongoDB Atlas Free](https://www.mongodb.com/docs/atlas/tutorial/deploy-free-tier-cluster/)
