# Operations Quick Reference

Everyday commands for Linux and Kubernetes. Replace `prod-cluster`, `shop` and `web` with your own context, namespace and workload.
Everything on this page only reads, except the section "Changes".

## Pod health
```
kubectl --context prod-cluster -n shop get pods -o wide
kubectl --context prod-cluster -n shop get pods -o wide | grep -vE 'Running|Completed'
kubectl --context prod-cluster -n shop describe pod web-0
```

## Logs
```
kubectl --context prod-cluster -n shop logs deploy/web --since=30m --timestamps
kubectl --context prod-cluster -n shop logs web-0 --previous --tail=200
```

## Resource usage
```
kubectl --context prod-cluster top nodes
kubectl --context prod-cluster -n shop top pods --containers | sort -k3 -h -r | head -30
```

## Warning events
```
kubectl --context prod-cluster -n shop get events --field-selector type=Warning --sort-by=.lastTimestamp | tail -40
```

## What may I do here?
```
kubectl --context prod-cluster -n shop auth can-i --list
```

## Linux host
```
df -h
free -h
uptime
systemctl --failed
journalctl -p err --since '30 min ago' --no-pager | tail -100
ss -ltnp
```

## Certificates
```
openssl x509 -enddate -noout -in /etc/ssl/certs/site.pem
```

## Changes
Check the context and namespace before you press Enter.
```
kubectl --context prod-cluster -n shop rollout restart deploy/web
kubectl --context prod-cluster -n shop rollout status deploy/web
kubectl --context prod-cluster -n shop rollout undo deploy/web
```
