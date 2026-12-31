#!/bin/bash
# Real OpenSSH test host for the DVSynq E2E suite (Linux, run as root).
# Port 2222: normal sshd (AllowTcpForwarding yes). Port 2223: hardened sshd (AllowTcpForwarding no).
# Port 2224: no SFTP subsystem (DVSynq Transfer must fall back to SCP).
# Port 2225: key-only sshd like a cloud VM (AWS EC2): user ec2-user, no passwords, keys in /etc/ssh/e2e/client/.
set -euo pipefail
id opsuser >/dev/null 2>&1 || useradd -m -s /bin/bash opsuser
echo 'opsuser:E2e-Passw0rd!' | chpasswd
mkdir -p /run/sshd /etc/ssh/e2e /home/opsuser/logs /home/opsuser/uploads
test -f /etc/ssh/ssh_host_ed25519_key || ssh-keygen -A
cat > /etc/ssh/e2e/sshd_2222.conf <<'CONF'
Port 2222
ListenAddress 127.0.0.1
PasswordAuthentication yes
KbdInteractiveAuthentication yes
PermitRootLogin no
AllowTcpForwarding yes
GatewayPorts no
UsePAM yes
PidFile /run/sshd_2222.pid
X11Forwarding yes
X11UseLocalhost yes
AcceptEnv LANG LC_* DVS_*
Subsystem sftp internal-sftp
CONF
sed -e 's/^Port 2222/Port 2223/' -e 's/^AllowTcpForwarding yes/AllowTcpForwarding no/' -e 's#/run/sshd_2222.pid#/run/sshd_2223.pid#' \
  /etc/ssh/e2e/sshd_2222.conf > /etc/ssh/e2e/sshd_2223.conf
sed -e 's/^Port 2222/Port 2224/' -e 's#/run/sshd_2222.pid#/run/sshd_2224.pid#' -e '/^Subsystem sftp/d' \
  /etc/ssh/e2e/sshd_2222.conf > /etc/ssh/e2e/sshd_2224.conf
sed -e 's/^Port 2222/Port 2225/' -e 's#/run/sshd_2222.pid#/run/sshd_2225.pid#' -e 's/^PasswordAuthentication yes/PasswordAuthentication no/' \
  -e 's/^KbdInteractiveAuthentication yes/KbdInteractiveAuthentication no/' /etc/ssh/e2e/sshd_2222.conf > /etc/ssh/e2e/sshd_2225.conf
echo 'AuthenticationMethods publickey' >> /etc/ssh/e2e/sshd_2225.conf
echo 'AllowUsers ec2-user' >> /etc/ssh/e2e/sshd_2225.conf
# an account that may forward ports but has no shell (PuTTY: "Don't start a shell or command at all")
id tunnelonly >/dev/null 2>&1 || useradd -m -s /usr/sbin/nologin tunnelonly
echo 'tunnelonly:E2e-Passw0rd!' | chpasswd
grep -qx /usr/sbin/nologin /etc/shells || echo /usr/sbin/nologin >> /etc/shells          # PAM lets it sign in
id ec2-user >/dev/null 2>&1 || useradd -m -s /bin/bash ec2-user
passwd -l ec2-user >/dev/null 2>&1 || true
usermod -p '*' ec2-user 2>/dev/null || true          # no password at all, but not "locked" for key logins
C=/etc/ssh/e2e/client
rm -rf "$C"; mkdir -p "$C" /home/ec2-user/.ssh
ssh-keygen -q -t rsa -b 2048 -m PEM -N '' -C ec2-keypair -f "$C/ec2-keypair.pem"      # what the EC2 console downloads
mv "$C/ec2-keypair.pem.pub" "$C/ec2-keypair.pub"
cat "$C/ec2-keypair.pub" > /home/ec2-user/.ssh/authorized_keys
if command -v puttygen >/dev/null; then                    # the same kinds of key PuTTYgen makes on Windows
  printf 'Ec2-Passphr4se\n' > "$C/.pass"
  puttygen -q -t ed25519 -C ec2-ed25519 -o "$C/ec2-ed25519.ppk" --new-passphrase /dev/null
  puttygen -q -t rsa -b 2048 -C ec2-rsa-v2 -o "$C/ec2-rsa-v2.ppk" --ppk-param version=2 --new-passphrase /dev/null
  puttygen -q -t ecdsa -b 256 -C ec2-ecdsa -o "$C/ec2-ecdsa.ppk" --new-passphrase /dev/null
  puttygen -q -t ed25519 -C ec2-protected -o "$C/ec2-protected.ppk" --new-passphrase "$C/.pass"
  puttygen "$C/ec2-keypair.pem" -O private -o "$C/ec2-keypair.ppk" --new-passphrase /dev/null    # EC2 .pem converted
  for k in ec2-ed25519 ec2-rsa-v2 ec2-ecdsa; do puttygen "$C/$k.ppk" -L >> /home/ec2-user/.ssh/authorized_keys; done
  puttygen "$C/ec2-protected.ppk" -L --old-passphrase "$C/.pass" >> /home/ec2-user/.ssh/authorized_keys
fi
chown -R ec2-user:ec2-user /home/ec2-user/.ssh; chmod 700 /home/ec2-user/.ssh; chmod 600 /home/ec2-user/.ssh/authorized_keys
chmod 755 "$C"; chmod 644 "$C"/*                            # test client keys (lab only)
/usr/sbin/sshd -t -f /etc/ssh/e2e/sshd_2222.conf
/usr/sbin/sshd -t -f /etc/ssh/e2e/sshd_2223.conf
/usr/sbin/sshd -t -f /etc/ssh/e2e/sshd_2224.conf
/usr/sbin/sshd -t -f /etc/ssh/e2e/sshd_2225.conf
pkill -f 'sshd -f /etc/ssh/e2e/' || true
/usr/sbin/sshd -f /etc/ssh/e2e/sshd_2222.conf
/usr/sbin/sshd -f /etc/ssh/e2e/sshd_2223.conf
/usr/sbin/sshd -f /etc/ssh/e2e/sshd_2224.conf
/usr/sbin/sshd -f /etc/ssh/e2e/sshd_2225.conf
command -v scp >/dev/null || { echo "scp binary missing on the test host"; exit 1; }
# real system logs available on this host + an application log
cp /var/log/dpkg.log /home/opsuser/logs/dpkg.log 2>/dev/null || true
cp /var/log/apt/history.log /home/opsuser/logs/apt-history.log 2>/dev/null || true
chown -R opsuser:opsuser /home/opsuser
# TLS certificates for "find certificates expiring in 30 days" (one expiring in 10 days, one in 400 days)
mkdir -p /home/opsuser/certs
openssl req -x509 -newkey rsa:2048 -nodes -days 10 -subj "/CN=prod-ingress-alpha.example.net" \
  -keyout /home/opsuser/certs/prod-ingress.key -out /home/opsuser/certs/prod-ingress.crt 2>/dev/null
openssl req -x509 -newkey rsa:2048 -nodes -days 400 -subj "/CN=grafana-charlie.example.net" \
  -keyout /home/opsuser/certs/grafana.key -out /home/opsuser/certs/grafana.crt 2>/dev/null
chown -R opsuser:opsuser /home/opsuser
# four PROD "sites" (one account each) with deliberately different app configs - for "compare configuration across all four sites"
for site in alpha bravo charlie delta; do
  id "$site" >/dev/null 2>&1 || useradd -m -s /bin/bash "$site"
  echo "$site:E2e-Passw0rd!" | chpasswd
  mkdir -p "/home/$site/prod"
done
cat > /home/alpha/prod/app.conf <<'C'
site=ALPHA
role=production
db_host=london-pg-01.prod.local
tls_min_version=1.3
max_sessions=200
order_sync=running
retention_days=30
C
sed -e 's/site=ALPHA/site=BRAVO/' -e 's/london-pg-01/oslo-pg-01/' /home/alpha/prod/app.conf > /home/bravo/prod/app.conf
sed -e 's/site=ALPHA/site=CHARLIE/' -e 's/london-pg-01/berlin-pg-01/' -e 's/tls_min_version=1.3/tls_min_version=1.2/' -e 's/role=production/role=preprod/' /home/alpha/prod/app.conf > /home/charlie/prod/app.conf
sed -e 's/site=ALPHA/site=DELTA/' -e 's/london-pg-01/dublin-pg-01/' -e 's/role=production/role=standby/' -e 's/order_sync=running/order_sync=stopped/' -e 's/max_sessions=200/max_sessions=50/' /home/alpha/prod/app.conf > /home/delta/prod/app.conf
for site in alpha bravo charlie delta; do chown -R "$site:$site" "/home/$site"; done
echo "sshd 2222 (forwarding yes), 2223 (forwarding no), 2224 (no SFTP subsystem), 2225 (key-only, ec2-user) running"
