build from xubuntu 22 and version of atril-1.26.0

![Translate process](sc1.png)
![Result](sc2.png)


# usage
```bash
./configure --prefix=`pwd`/install
make
make install

./install/bin/atril tes.pdf
#scroll sampai akhir

cp translate.py tes.pdf_translated
python3 translate.py

NOTE: server google translate harus udah jalan dan bisa diakses dengan
telnet <ip> 9090 lalu atur ROOT_PATH dan ip di translate.py
```

# Navigasi
```
1. double klik kiri    = memilih overlay untuk discroll atau edit
2. klik tengah(scroll) = edit overlay drag beserta textnya
3. klik kanan          = opsi
```
