# Kubernetes házi feladat – W1LSI7

Kétrétegű webalkalmazás (Nginx + Python/Flask) terhelésgenerátorral, Horizontal Pod Autoscalinggel és Helm charttal.

| Beállítás                          | Érték                                                      |
|------------------------------------|------------------------------------------------------------|
| Namespace                          | `w1lsi7`                                                   |
| Python image                       | `ghcr.io/sboti03/container-cloud-python:2.0`               |
| Python Service port (RandomPort-1) | `7319`                                                     |
| Nginx NodePort (RandomPort-2)      | `32609`                                                    |
| Helm chart / release               | `W1LSI7HW` a `helm/webapp` mappában, release neve `webapp` |

---

## 1. Az alkalmazás

| Komponens         | Kubernetes objektumok                                                               | Feladat                                                                                                   |
|-------------------|-------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------|
| Nginx frontend    | Deployment `nginx-frontend` (1 replika), NodePort Service, ConfigMap `nginx-config` | Kiszolgálja az `index.html`-t, a `/api/*` és `/health` kéréseket továbbítja a Python backendnek           |
| Python backend    | Deployment `python-backend` (2–5 replika), ClusterIP Service, HPA `python-hpa`      | Flask API: `/api/message`, `/api/info`, `/api/compute`, `/health`                                         |
| Terhelésgenerátor | Deployment `python-load-generator` (1 replika), ConfigMap `load-generator-config`   | Ugyanaz az image, mint a backendé, `APP_MODE=load-generator` móddal, kötegekben hívja a `/api/compute`-ot |

A terhelésgenerátor közvetlenül a Python Service-t hívja, nem az Nginxen keresztül.

A backend végpontjai:

| Végpont                  | Válasz                                                                                                                           |
|--------------------------|----------------------------------------------------------------------------------------------------------------------------------|
| `/api/message`           | `{"message": "Hello from Python 2.0!", "application": "Kubernetes homework"}`                                                    |
| `/api/info`              | A kiszolgáló pod neve (`hostname`, a konténer környezetéből) és az alkalmazás verziója (`version`)                               |
| `/api/compute?seconds=N` | `N` másodpercig prímszámokat keres (alapértelmezés 5, legfeljebb 15), és visszaadja az eredményt, a futási időt és a hostname-et |
| `/health`                | HTTP 200, `{"status": "UP"}`, erre épül a readiness és a liveness probe                                                          |

## 2. A repó felépítése

```
.
├── python-app/                 A Python alkalmazás (backend és terhelésgenerátor egy image-ben)
│   ├── app.py                  Belépési pont: APP_MODE alapján indítja a szervert vagy a terhelésgenerátort,
│   │                           SIGTERM-re szabályosan leáll
│   ├── server.py               Flask API (/api/message, /api/info, /api/compute, /health)
│   ├── load_generator.py       Terhelésgenerátor (requests + ThreadPoolExecutor)
│   ├── requirements.txt        Flask, requests
│   └── Dockerfile              python:3.12-slim alapú image, 5000-es port
├── nginx/
│   ├── index.html              A frontend oldal (gombok a három API-hívásra)
│   └── nginx.conf              Reverse proxy sablon: proxy_pass ${BACKEND_URL}
├── k8s/                        Sima Kubernetes manifestek (a Helm chart előtt készültek)
│   ├── python-deployment.yaml, python-service.yaml, python-hpa.yaml
│   ├── nginx-deployment.yaml, nginx-service.yaml, nginx-configmap.yaml
│   └── load-generator-deployment.yaml, load-generator-configmap.yaml
├── helm/webapp/                A W1LSI7HW Helm chart
│   ├── Chart.yaml
│   ├── values.yaml             Minden állítható érték (image, replikák, erőforrások, HPA, portok, terhelés)
│   ├── files -> ../../nginx    Symlink: a chart az nginx/ mappa fájljaiból építi a ConfigMapet
│   ├── templates/              8 erőforrás-template + _helpers.tpl
│   └── README.md               A chart leírása és értéktáblázata
├── deploy.sh                   Telepítés vagy frissítés Helmmel, egy paranccsal
├── compose.yaml                Helyi futtatás Docker Compose-zal, Kubernetes nélkül
├── README.md                   Ez a dokumentáció
```

## 3. A Docker image elkészítése

Egyetlen image két módban fut, a módot az `APP_MODE` környezeti változó választja ki: `server` (alapértelmezett) vagy
`load-generator`.

```bash
docker build --build-arg APP_VERSION=2.0 -t ghcr.io/sboti03/container-cloud-python:2.0 python-app
docker push ghcr.io/sboti03/container-cloud-python:2.0
```

### 3.1 Helyi futtatás Kubernetes nélkül

```bash
docker compose up --build    # utána: http://localhost:8080
```

---

## 4. Telepítés

### 4.1 Az image elkészítése

A Python image-et helyben buildeltem és teszteltem Docker Compose-zal. Mind a négy végpont helyes választ adott.
Ezután feltöltöttem a ghcr.io-ra `1.0` taggel.

### 4.2 Első telepítés és a felmerült hibák

Az első telepítés nem sikerült elsőre, két hiba jött elő:

1. **Foglalt NodePort.** Eredetileg a `31847`-es NodePortot választottam, de a telepítés ezzel a hibával állt le:
   `spec.ports[0].nodePort: Invalid value: 31847: provided port is already allocated`. Új portot választottam (`32609`),
   eltávolítottam a félresikerült release-t (`helm uninstall`), majd újratelepítettem.
2. **`ImagePullBackOff`.** A Python podok nem indultak el, mert a ghcr.io package alapértelmezetten privát volt, a
   cluster pedig hitelesítés nélkül próbálta letölteni. A package-et publikusra állítottam, ezután a podok elindultak.

Ezek után a `./deploy.sh` sikeresen telepítette az alkalmazást.

## 5. Funkcionális tesztek

A frontendet böngészőben nyitottam meg, és kipróbáltam mindhárom gombot.

![A frontend](docs/screenshots/01-frontend.png)

| `/api/message`                                       | `/api/compute` (3 mp)                                |
|------------------------------------------------------|------------------------------------------------------|
| ![message](docs/screenshots/02-frontend-message.png) | ![compute](docs/screenshots/04-frontend-compute.png) |

A `/api/info` többszöri hívására különböző podok válaszoltak, tehát a Service elosztja a kéréseket a replikák között:

| 1. hívás                                           | Egy későbbi hívás                                  |
|----------------------------------------------------|----------------------------------------------------|
| ![info a](docs/screenshots/03-frontend-info-a.png) | ![info b](docs/screenshots/03-frontend-info-b.png) |

Ugyanezt parancssorból is ellenőriztem. A frontend mind a 4 worker node IP-címén HTTP 200-at adott. Az alábbi
kimenet a végleges, 2.0-s verzióval készült: 10 kérésre 5 különböző backend pod válaszolt.

![Frontend és API tesztek](docs/screenshots/01-03-frontend-api.png)

A `curl ".../api/compute?seconds=10"` 10,0 másodperc alatt futott le, és a válaszban szerepelt a kiszolgáló pod neve.

## 6. Terhelésgenerálás és erőforrás-kezelés

### 6.1 Az erőforrás-beállítások

| Komponens         | CPU request | CPU limit | Memória request | Memória limit |
|-------------------|-------------|-----------|-----------------|---------------|
| Python backend    | 100m        | 500m      | 128Mi           | 256Mi         |
| Nginx frontend    | 50m         | 250m      | 64Mi            | 128Mi         |
| Terhelésgenerátor | 50m         | 200m      | 64Mi            | 128Mi         |

### 6.2 A terheléses kísérletek

| Kísérlet        | INTERVAL | DURATION | CONCURRENT | Mért eredmény                                 |
|-----------------|----------|----------|------------|-----------------------------------------------|
| Alacsony        | 10       | 1        | 1          | 1–24 % / 50 %, a HPA 2 replikára állt vissza  |
| Alapértelmezett | 1        | 5        | 3          | 156–272 % / 50 %, a HPA 5 replikára skálázott |

A közepes (2/5/3) és a magas (1/10/10) konfigurációt nem futtattam külön. Már az alapértelmezett terhelés is jóval
50 % fölé vitte a backendet, és a HPA elérte a maximális 5 replikát, így erősebb terhelés ezen nem változtatott volna.

A terhelést Helmmel állítottam:
`./deploy.sh --set loadGenerator.config.requestInterval=10 --set loadGenerator.config.computeDuration=1 --set loadGenerator.config.concurrentRequests=1`.

### 6.3 CPU-használat terhelés alatt

Az alapértelmezett terhelés alatt a terhelt backend podok egyenként 135–298m CPU-t használtak, vagyis a 100m-es
request 1,3–3-szorosát (a kép pillanatában egy pod épp nem kapott kérést, az 1m-en állt). A terhelésgenerátor csak
2m-et, az nginx 1m-et. A memóriahasználat végig alacsony maradt (podonként 7–24Mi).

![CPU-használat és HPA-felskálázás](docs/screenshots/07-08-cpu-load-hpa-scale-up.png)

## 7. Horizontal Pod Autoscaling

### 7.1 A konfiguráció

A `python-hpa` (`autoscaling/v2`) a `python-backend` Deploymentet skálázza 2 és 5 replika között, 50 %-os átlagos
CPU-kihasználtságra. A működés részletes magyarázata a 11.2 pontban van.

### 7.2 A – minimális replikaszám és B – felskálázás

Telepítés után a backend 2 replikával indult. Az alapértelmezett terhelés hatására a HPA kb. 2 percen belül előbb 4,
majd 5 replikára skálázott (`Scaled up replica set … to 4 from 2`, `… to 5 from 4`). 5 fölé nem
ment: a HPA `ScalingLimited: TooManyReplicas` állapotot jelzett, vagyis a számított érték több lett volna, mint a
megengedett maximum.

### 7.3 C – leskálázás

Alacsony terhelésre állítottam a terhelésgenerátort. A CPU-kihasználtság kb. másfél perc alatt 183 %-ról
5 %-ra esett (közben a 7.4-ben leírt hiba miatt átmenetileg 272 %-ra ugrott). A HPA kivárta az 5 perces
stabilizációs ablakot, majd 14:32-kor 5-ről 3-ra, 14:33-kor 2-re csökkentette a replikákat. Ezután alacsony terhelés
mellett 2 replikán maradt, 19 % / 50 % kihasználtsággal. Ez egyben az A kísérlet
igazolása is.

![HPA leskálázás](docs/screenshots/09-hpa-scale-down.png)

### 7.4 Hiba, amit a mérés közben javítottam

Az első upgrade-nél azt láttam, hogy a `helm upgrade` visszaállította a Deploymentet 2 replikára, felülírva a HPA által
beállított 5-öt. Emiatt 3 pod leállt, a HPA pedig azonnal újra felskálázott. A javítás a `lookup`-os replikaszám a
`python-deployment.yaml`-ban. A javítás után egy upgrade már megtartotta az 5 replikát.

## 8. Hibatűrés

### 8.1 Python pod törlése

```bash
kubectl delete pod <python-backend pod> -n w1lsi7
```

A ReplicaSet azonnal létrehozott egy új podot, amely 5 másodperc alatt `1/1 Running` állapotba került. Közben a
`/api/info` folyamatosan válaszolt, felváltva a megmaradt és az új podról.

![Python pod törlése](docs/screenshots/10-python-pod-delete.png)

### 8.2 Nginx pod törlése

```bash
kubectl delete pod -l app=nginx-frontend -n w1lsi7
```

Az új nginx pod 11 másodperc alatt lett Ready, ezután a frontend ismét HTTP 200-at adott. Mivel az nginx 1 replikával
fut, erre a kb. 11 másodpercre a frontend elérhetetlen volt (`000`). A kimenet egy részét a mentés közben két
egymásra író `tee` felülírta, ezért a fájl végére egy utólagos ellenőrzést is rögzítettem.

![Nginx pod törlése](docs/screenshots/11-nginx-pod-delete.png)

## 9. Konfiguráció és alkalmazás frissítése

### 9.1 A terhelésgenerátor konfigurációjának módosítása

A `./deploy.sh` futtatásával, `--set` paraméterekkel alacsony terhelésre állítottam a terhelésgenerátort (2. revízió).
A ConfigMap megváltozott, a `checksum/config` annotáció miatt a terhelésgenerátor podja kézi újraindítás nélkül
lecserélődött. Az új beállítás hatása a CPU-kihasználtság gyors esésében látszott.

![Helm upgrade alacsony terhelésre](docs/screenshots/15-helm-upgrade-low-load.png)

### 9.2 A Python alkalmazás frissítése: rolling update

A `/api/message` üzenetét „Hello from Python 2.0!”-ra módosítottam, és ugyanebben a verzióban SIGTERM-kezelést is
tettem az alkalmazásba. Korábban a Python 1-es PID-ként nem reagált a SIGTERM-re, ezért a Kubernetes csak a 30
másodperces türelmi idő után tudta leállítani a podokat. A javítás után helyben mérve a terhelésgenerátor 1,6, a
szerver 0,2 másodperc alatt állt le. Az image-et `2.0` taggel buildeltem és töltöttem fel.

A frissítést `./deploy.sh --set python.image.tag=2.0` paranccsal indítottam (3. revízió). A `maxSurge: 1,
maxUnavailable: 0` stratégia miatt a Kubernetes egyszerre csak egy új podot indított, és csak akkor állított le egy
régit, amikor az új már Ready volt. A rollout alatt másodpercenként hívtam a `/api/info`-t: a 60 kérésből egyik sem
hibázott, és látszik az átállás, előbb csak 1.0, aztán vegyesen 1.0 és 2.0, végül csak 2.0 válaszok jöttek. A régi
ReplicaSet 0 replikára ment.

![Rolling update 2.0-ra](docs/screenshots/13-rolling-update-2.0.png)

Végül a `values.yaml`-ban is `2.0`-ra állítottam az image tag-et, és újra telepítettem. Ennél a frissítésnél a 45
ellenőrző kérésből mind HTTP 200-at adott, és a HPA által beállított 5 replika megmaradt.

## 10. Helm

### 10.1 Validálás, telepítés, upgrade

A `helm lint ./helm/webapp` hibát nem talált, a `helm template` mind a 8 erőforrást renderelte. A release-t a
`./deploy.sh` telepítette és frissítette, a `helm history` a telepítést és a két upgrade-et mutatta (1–3. revízió).

### 10.2 Eltávolítás és újratelepítés

```bash
helm uninstall webapp -n w1lsi7
```

Az uninstall törölte a release által létrehozott összes erőforrást: a 3 Deploymentet a ReplicaSetjeikkel és
podjaikkal, a 2 Service-t, a 2 ConfigMapet és a HPA-t. A `helm list` üres lett, a frontend nem válaszolt.
Ezután a `./deploy.sh` „not found, installing...” üzenettel újratelepítette az alkalmazást, és kb.
20 másodperc múlva minden pod `Running` volt.

![Helm uninstall és újratelepítés](docs/screenshots/16-helm-uninstall.png)

## 11. Kérdések és válaszok

A feladatleírásban feltett kérdések és a válaszaim.

### 11.1 Erőforrás-kezelés

1. **Mi a különbség a CPU request és a CPU limit között?** A scheduler a *request* alapján helyezi el a podot: a
   node-on legalább ennyi lefoglalatlan CPU-nak kell lennie, és ennyi a podnak garantált. A *limit* az a felső határ,
   amennyi CPU-t a konténer legfeljebb használhat.
2. **Mi történik, ha egy konténer több CPU-t használna a limitjénél?** A kernel fojtja (CFS quota): lassabban fut, de
   nem állítják le.
3. **Mi történik, ha egy konténer túllépi a memórialimitjét?** A memóriát nem lehet fojtani, ezért a kernel OOM-killel
   leállítja a konténert (`OOMKilled`), és a kubelet a restart policy szerint újraindítja.
4. **Miért fontos a CPU request a HPA-nak?** A HPA a CPU-kihasználtságot a *request* százalékában méri. Request nélkül
   nem számolható kihasználtság, ilyenkor a HPA `<unknown>`-t mutat.
5. **Melyik komponens használja a legtöbb CPU-t magas terhelésnél?** A `python-backend` podok, mert ők számolják a
   prímeket. A mérés ezt igazolta: a backend podok 135–298m-et, a terhelésgenerátor 2m-et használt, mert szinte csak a
   HTTP válaszokra vár.

### 11.2 A CPU request, a kihasználtság és a HPA kapcsolata

A HPA a CPU-kihasználtságot a pod CPU-használata és a CPU request hányadosaként számolja. A backend requestje 100m,
így az 50 %-os cél podonként kb. 50m átlagos használatot jelent. Mivel a limit 500m, egy pod 500 %-os kihasználtságig
is felmehet. A HPA a `kívánt = ceil(jelenlegi replikák × jelenlegi kihasználtság / 50 %)` képlettel számolja a
szükséges replikaszámot, majd 2 és 5 közé szorítja. Például 2 replika 233 %-os kihasználtság mellett
`ceil(2 × 233 / 50) = 10` replikát kívánna, ebből a maximum miatt 5 lesz. Leskálázás előtt a HPA kivárja az
alapértelmezett 5 perces stabilizációs ablakot, hogy egy rövid terheléscsökkenés ne okozzon ingadozást. A request tehát
közvetlenül meghatározza, mikor skáláz a HPA: kisebb request mellett ugyanaz a CPU-használat nagyobb kihasználtságot
jelent, így korábban skáláz fel.

### 11.3 Hibatűrés

1. **Mi a Deployment szerepe?** Az alkalmazás kívánt állapotát írja le: melyik image, hány replika, milyen
   erőforrások és probe-ok. ReplicaSeteket kezel. Ha a pod template megváltozik (pl. új image tag), új ReplicaSetet hoz
   létre és rolling update-et végez. A régi ReplicaSeteket megtartja, így egy frissítés visszaállítható.
2. **Mi a ReplicaSet szerepe?** Gondoskodik róla, hogy mindig a megadott számú, egyforma pod fusson. A label
   selectorával megszámolja a hozzá tartozó podokat: ha kevés van, újat hoz létre, ha sok, törli a feleslegeseket.
   Általában a Deployment kezeli, nem kézzel hozzuk létre.
3. **Mi a Service szerepe?** A változó podhalmaznak (label alapján kiválasztva) egyetlen stabil virtuális IP-t és
   DNS-nevet ad (pl. `python-backend:7319`), és elosztja a forgalmat a Ready podok között. A podok IP-címe minden
   újralétrehozáskor megváltozik, a Service ezt elrejti. A NodePort típusú Service (`nginx-frontend`) ezen felül minden
   node-on megnyit egy portot a külső eléréshez.
4. **Miért nem rontja el végleg az alkalmazást egy pod törlése?** A pod csak egy példány, a kívánt replikaszám a
   ReplicaSetben van tárolva. Ha egy pod törlődik, a ReplicaSet controller azonnal újat indít. Amíg az új pod elindul,
   a Service csak a megmaradt Ready podokra küld forgalmat. A backendnek legalább két replikája van, így végig elérhető
   marad, az egyetlen nginx pod csak arra a néhány másodpercre esik ki, amíg az utódja Ready lesz.
5. **Mi történik a HPA replikaszámával, ha egy Python podot törlünk?** Semmi. A HPA a Deployment `spec.replicas`
   mezőjét állítja, és egy pod törlése ezt nem változtatja meg. A ReplicaSet pótolja a podot, hogy ugyanannyi fusson,
   mint előtte. A HPA csak akkor módosítja a replikaszámot, ha a mért CPU-kihasználtság változik, a még nem Ready podot
   kihagyja a számításból.

A válaszok a feladat kérésének megfelelően a [`README.txt`](README.txt) fájlban is megtalálhatók.

### 11.4 Mit töröl a `helm uninstall`, és mi lesz a namespace-szel?

A `helm uninstall webapp -n w1lsi7` a release által létrehozott összes erőforrást törli: a 3 Deploymentet (és velük a
ReplicaSeteket és podokat), a 2 Service-t, a 2 ConfigMapet és a HPA-t, valamint a release előzményeit.