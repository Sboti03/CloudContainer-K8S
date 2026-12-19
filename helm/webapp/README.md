# W1LSI7HW Helm chart

A teljes házi feladat alkalmazást telepíti: Python backend (Deployment, ClusterIP Service, HPA), Nginx frontend
(Deployment, NodePort Service, ConfigMap) és a terhelésgenerátor (Deployment, ConfigMap).

A `files/` symlink a repó `nginx/` mappájára; az `nginx-config` ConfigMap az `nginx.conf`-ból és az `index.html`-ből
készül.

```bash
helm lint ./helm/webapp
helm template webapp ./helm/webapp --namespace w1lsi7
../../deploy.sh                       # a "webapp" release telepítése vagy frissítése a w1lsi7 namespace-ben
helm uninstall webapp -n w1lsi7
```

## Értékek

| Kulcs                                           | Alapértelmezés                                   |
|-------------------------------------------------|--------------------------------------------------|
| `python.image.repository` / `python.image.tag`  | `ghcr.io/sboti03/container-cloud-python` / `2.0` |
| `python.replicas`                               | `2`                                              |
| `python.service.port`                           | `7319`                                           |
| `python.resources`                              | request `100m` / `128Mi`, limit `500m` / `256Mi` |
| `hpa.minReplicas` / `hpa.maxReplicas`           | `2` / `5`                                        |
| `hpa.targetCPUUtilizationPercentage`            | `50`                                             |
| `nginx.image.repository` / `nginx.image.tag`    | `nginx` / `stable-alpine`                        |
| `nginx.replicas`                                | `1`                                              |
| `nginx.service.type` / `nginx.service.nodePort` | `NodePort` / `32609`                             |
| `nginx.resources`                               | request `50m` / `64Mi`, limit `250m` / `128Mi`   |
| `loadGenerator.replicas`                        | `1`                                              |
| `loadGenerator.resources`                       | request `50m` / `64Mi`, limit `200m` / `128Mi`   |
| `loadGenerator.config.requestInterval`          | `1`                                              |
| `loadGenerator.config.computeDuration`          | `5`                                              |
| `loadGenerator.config.concurrentRequests`       | `3`                                              |

Ha az Nginx vagy a terhelésgenerátor ConfigMapje megváltozik, a hozzá tartozó podok automatikusan újraindulnak
(`checksum/config` annotáció).
