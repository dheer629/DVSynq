# PROD Quick Reference (snippet pack)

Literal commands per site. Context / namespace pairs:
| Site | Context | Namespace |
|---|---|---|
| ALPHA k8s2 | alpha9-11-k8s2-oidc | alpha9-prod-app-1152 |
| ALPHA k8s1 | alpha9-11-k8s1-oidc | alpha9-prod-app-1131 |
| CHARLIE k8s1 | charlie9-11-k8s1-oidc | charlie9-prod-app-1131 |

## Pod health
```
kubectl --context alpha9-11-k8s2-oidc -n alpha9-prod-app-1152 get pods -o wide | grep -vE 'Running|Completed'
kubectl --context alpha9-11-k8s1-oidc -n alpha9-prod-app-1131 get pods -o wide | grep -vE 'Running|Completed'
kubectl --context charlie9-11-k8s1-oidc -n charlie9-prod-app-1131 get pods -o wide | grep -vE 'Running|Completed'
```

## Resource usage (kdash style)
```
kubectl --context alpha9-11-k8s2-oidc -n alpha9-prod-app-1152 top pods --containers | sort -k3 -h -r | head -30
kubectl --context alpha9-11-k8s2-oidc -n alpha9-prod-app-1152 top pods | grep -E '^app-fm-fileserver6-'
```

## Warning events
```
kubectl --context alpha9-11-k8s2-oidc -n alpha9-prod-app-1152 get events --field-selector type=Warning --sort-by=.lastTimestamp | tail -40
```

## GenericDB (PG_MENU style, no host psql)
```
kubectl --context alpha9-11-k8s2-oidc -n alpha9-prod-app-1152 get pods | grep app-genericdb-genericdb
```
Then exec into the genericdb pod name shown and run psql against fm_db_master.

## BRO backups (read-only)
```
kubectl --context alpha9-11-k8s2-oidc -n alpha9-prod-app-1152 get pods | grep -i bro
```

## SEC access management (Keycloak) logs
```
kubectl --context alpha9-11-k8s2-oidc -n alpha9-prod-app-1152 logs -l app.kubernetes.io/name=app-sec-access-mgmt --all-containers --since=30m --timestamps | grep -Ei 'LOGIN|ERROR'
```

## Notes
- BRAVO and DELTA are production sites; DELTA is the GR site where stopped File Mediation flows are expected.
- Data flow: UPSTREAM (FEEDER) sends data to PROD, PROD processes it.
