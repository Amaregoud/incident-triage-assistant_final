# 📘 Incident Triage Runbook

This runbook provides step-by-step response procedures for every incident type supported by the Incident Triage Assistant. Each section maps directly to a rule in `rules/rules.json`.

---

## Table of Contents

1. [High CPU Usage](#high-cpu-usage)
2. [High Error Rate](#high-error-rate)
3. [Slow Response](#slow-response)
4. [High Memory Usage](#high-memory-usage)
5. [Brute Force Attack](#brute-force-attack)
6. [DDoS Attack](#ddos-attack)
7. [Firewall Breach](#firewall-breach)
8. [Port Scanning Activity](#port-scanning-activity)
9. [Unauthorized Access](#unauthorized-access)
10. [High Network Latency](#high-network-latency)

---

## High CPU Usage

**Trigger:** `cpu_usage > 90`
**Severity:** HIGH
**Escalation:** SEV-1

### Immediate Steps
- Restart service
- Check running processes
- Scale infrastructure
- Analyze CPU-intensive tasks

### Diagnostic Commands
```bash
# Check top CPU-consuming processes
top -o %CPU

# Check service status
systemctl status <service-name>

# View CPU metrics
vmstat 1 10
```

### Resolution Checklist
- [ ] Identify the process consuming the most CPU
- [ ] Check for infinite loops or runaway threads
- [ ] Review recent deployments that could have caused regression
- [ ] Scale horizontally if load is legitimate
- [ ] Notify the development team if a code fix is required

---

## High Error Rate

**Trigger:** `error_rate > 50`
**Severity:** HIGH
**Escalation:** SEV-1

### Immediate Steps
- Check logs
- Validate API endpoints
- Debug recent changes
- Verify database connectivity

### Diagnostic Commands
```bash
# Tail application error logs
tail -f /var/log/app/error.log

# Check HTTP error rate (e.g., nginx)
grep ' 5[0-9][0-9] ' /var/log/nginx/access.log | wc -l

# Test API health endpoint
curl -I https://<your-api>/health
```

### Resolution Checklist
- [ ] Check the most recent deployment or config change
- [ ] Verify external service dependencies (DB, cache, message queues)
- [ ] Roll back if a bad deployment is confirmed
- [ ] Set up alerting thresholds to catch future spikes early

---

## Slow Response

**Trigger:** `response_time > 1000` (ms)
**Severity:** MEDIUM
**Escalation:** SEV-2

### Immediate Steps
- Optimize database queries
- Check network latency
- Analyze slow API endpoints
- Restart overloaded services

### Diagnostic Commands
```bash
# Check slow query logs (MySQL)
mysqldumpslow -s t /var/log/mysql/slow.log

# Measure API response time
curl -o /dev/null -s -w "%{time_total}\n" https://<your-api>/endpoint

# Check active DB connections
SHOW PROCESSLIST;
```

### Resolution Checklist
- [ ] Identify the slowest endpoints from APM traces
- [ ] Add or optimize database indexes
- [ ] Enable query result caching where appropriate
- [ ] Check for N+1 query problems in application code

---

## High Memory Usage

**Trigger:** `memory_usage > 80`
**Severity:** MEDIUM
**Escalation:** SEV-2

### Immediate Steps
- Check memory leaks
- Restart service
- Analyze memory-consuming applications
- Increase memory resources if needed

### Diagnostic Commands
```bash
# Check memory usage by process
ps aux --sort=-%mem | head -20

# Check total memory stats
free -h

# Analyze JVM heap (Java services)
jmap -heap <pid>
```

### Resolution Checklist
- [ ] Identify the top memory-consuming process
- [ ] Check for memory leaks using a profiler (e.g., Valgrind, JProfiler)
- [ ] Restart affected services as a short-term fix
- [ ] Increase instance memory or add more nodes if load is legitimate

---

## Brute Force Attack

**Trigger:** `failed_login_attempts > 200`
**Severity:** HIGH
**Escalation:** SEV-1

### Immediate Steps
- Block suspicious IP addresses
- Enable rate limiting
- Enable account lockout policies
- Review authentication logs
- Enable multi-factor authentication

### Diagnostic Commands
```bash
# Find IPs with most failed logins (auth.log)
grep "Failed password" /var/log/auth.log | awk '{print $11}' | sort | uniq -c | sort -rn | head -20

# Block an IP with iptables
iptables -A INPUT -s <ATTACKER_IP> -j DROP

# Check fail2ban status
fail2ban-client status sshd
```

### Resolution Checklist
- [ ] Immediately block top attacking IPs at the firewall level
- [ ] Enable account lockout after N failed attempts
- [ ] Force password reset for any compromised accounts
- [ ] Enable MFA for all privileged accounts
- [ ] Review logs to determine if any accounts were successfully breached

---

## DDoS Attack

**Trigger:** `requests_per_second > 10000`
**Severity:** HIGH
**Escalation:** SEV-1

### Immediate Steps
- Enable DDoS protection
- Filter malicious traffic
- Block suspicious IP ranges
- Scale infrastructure temporarily
- Monitor traffic spikes

### Diagnostic Commands
```bash
# View current connection count by IP
netstat -ntu | awk '{print $5}' | cut -d: -f1 | sort | uniq -c | sort -nr | head -20

# Check inbound traffic rate (interface eth0)
iftop -i eth0

# Rate-limit with iptables
iptables -A INPUT -p tcp --dport 80 -m limit --limit 100/min -j ACCEPT
```

### Resolution Checklist
- [ ] Enable CDN-level DDoS protection (e.g., Cloudflare Under Attack mode)
- [ ] Activate rate limiting and traffic scrubbing rules
- [ ] Blackhole-route the attacking IP ranges if identifiable
- [ ] Temporarily scale up bandwidth/instances to absorb traffic
- [ ] Contact upstream ISP if attack exceeds infrastructure capacity
- [ ] Document attack vectors for post-incident review

---

## Firewall Breach

**Trigger:** `intrusion_attempts > 50`
**Severity:** HIGH
**Escalation:** SEV-1

### Immediate Steps
- Review firewall logs
- Block malicious traffic
- Verify firewall rules
- Isolate affected systems
- Alert security team

### Diagnostic Commands
```bash
# Review recent firewall drops/accepts
grep "DENIED" /var/log/firewall.log | tail -50

# Check current firewall rules
iptables -L -v -n

# Isolate a host from network (emergency)
iptables -I INPUT -s 0.0.0.0/0 -j DROP
iptables -I OUTPUT -d 0.0.0.0/0 -j DROP
```

### Resolution Checklist
- [ ] Identify which subnet/port was breached
- [ ] Patch or tighten the specific firewall rule that was bypassed
- [ ] Isolate any compromised hosts from the internal network
- [ ] Run a full vulnerability scan on affected segments
- [ ] File a security incident report and notify compliance team if required

---

## Port Scanning Activity

**Trigger:** `port_scan_attempts > 100`
**Severity:** MEDIUM
**Escalation:** SEV-2

### Immediate Steps
- Block suspicious IP addresses
- Enable intrusion detection systems
- Monitor unusual network activity
- Review open ports

### Diagnostic Commands
```bash
# View open ports
ss -tulpn

# Run nmap on own host to see attacker's view
nmap -sV localhost

# Check Snort/Suricata IDS logs
tail -f /var/log/snort/alert
```

### Resolution Checklist
- [ ] Confirm the scan source IP and block it at the perimeter
- [ ] Review which ports are unnecessarily exposed to the internet
- [ ] Close or firewall any non-essential open ports
- [ ] Enable an IDS (Snort, Suricata) if not already active
- [ ] Treat this as a reconnaissance phase — escalate if attacks follow

---

## Unauthorized Access

**Trigger:** `unauthorized_access_attempts > 50`
**Severity:** HIGH
**Escalation:** SEV-1

### Immediate Steps
- Reset compromised accounts
- Review authentication logs
- Enable MFA
- Restrict suspicious users
- Audit access permissions

### Diagnostic Commands
```bash
# Check recent successful logins
last -n 20

# View sudo usage logs
grep sudo /var/log/auth.log | tail -20

# List all active sessions
who -a
```

### Resolution Checklist
- [ ] Immediately revoke sessions and rotate credentials for impacted accounts
- [ ] Audit all access logs from the past 24–72 hours
- [ ] Enable MFA on all accounts, especially privileged users
- [ ] Conduct a full access permission audit (principle of least privilege)
- [ ] Notify users whose accounts may have been accessed without consent

---

## High Network Latency

**Trigger:** `network_latency > 500` (ms)
**Severity:** MEDIUM
**Escalation:** SEV-2

### Immediate Steps
- Check network infrastructure
- Analyze bandwidth usage
- Restart network devices
- Verify ISP connectivity
- Monitor packet loss

### Diagnostic Commands
```bash
# Measure latency to key hosts
ping -c 20 8.8.8.8

# Trace the route to identify the bottleneck
traceroute google.com

# Monitor bandwidth in real time
iftop -i eth0
```

### Resolution Checklist
- [ ] Run a traceroute to identify where latency is introduced
- [ ] Check if a specific network segment or ISP link is degraded
- [ ] Verify no BGP route changes have occurred
- [ ] Contact ISP if the problem is outside the infrastructure perimeter
- [ ] Consider failing over to a secondary network link if available

---

*Last updated: 2026-05-17 | Maintained by: Senior SRE Team*