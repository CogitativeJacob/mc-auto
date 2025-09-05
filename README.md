# MC-Auto Minecraft PaaS
> Fully automated, cloud-native Minecraft server deployment & management system

---
## Overview

The MC-Auto Minecraft PaaS is a fully automated system that provisions, manages, and scales Minecraft servers in Kubernetes with zero manual intervention.  

It integrates infrastructure-as-code, container orchestration, and cloud automation into one seamless platform — deploy a production-ready Minecraft server with a single API call or CLI command.

This project demonstrates expertise in:
- **Kubernetes & Helm** for container orchestration and templated deployments
- **FastAPI** for building a production-ready REST API
- **Go (Cobra)** for CLI tooling
- **Cloudflare API** for DNS automation
- **UniFi API** for networking automation
- **Infrastructure as Code (IaC)** with GitHub Actions (CI/CD), Helm, and Kubernetes manifests
- **Secure secrets & token handling**
- **Python Jinja templating** for dynamic Helm chart generation

**MVP Disclaimer:** This project is designed as a learning/resume showcase. It works end-to-end but may require tuning (e.g., TLS termination, HA storage, resource configs) for production-grade deployments.

---
## Features

- **One-click Minecraft Server Deployment** - Deploy customized Minecraft instances via API or CLI in seconds.
	- Server is automatically optimized with world borders and chunk pre-gen via Chunky for instant terrain rendering.
- **Automated DNS** - Cloudflare API integration automatically provisions subdomains.
- **Automated Port Forwarding** - Via UniFi API
- **SFTP Tunneling via FRP** - Automatically provisions FRP tunnel and SFTP service via Helm for secure proxied SFTP access to Minecraft server files.
- **Custom Helm Chart Templates** - Jinja-powered chart generation allows per-server config (ports, mods, plugins).
- **Scalable Kubernetes Backend** - Deploys on any Kubernetes cluster with persistent storage for world data.
- **CLI Tooling** - Go-based CLI for users to deploy, delete, restart, administer with RCON commands and more.
- **Secure & Hardened** - API authentication via Google OAuth, namespace isolation per user, and locked down permissions.

---
### Demonstration

Show possible general commands:
![commandlist](https://github.com/user-attachments/assets/cc867f76-cb2f-4ff2-bd88-8a868a505594)

Show options for server creation:
![servercreationoptions](https://github.com/user-attachments/assets/6023ace0-94fc-45d3-aa8d-56252ae04169)


Show possible server actions:
![actionslist](https://github.com/user-attachments/assets/551f0753-b6b3-4821-b336-1a9f49e9ff75)


List all owned servers:
![listserver](https://github.com/user-attachments/assets/f5eb0504-d416-4d34-bcbe-ff89c91dec2f)


Create a server:
![createserver](https://github.com/user-attachments/assets/10c73985-d511-43b2-a07b-7d02585faeb7)


Show details of a particular server:
![details](https://github.com/user-attachments/assets/c773d003-f2e0-48b4-8414-f413677f0d37)


Get real-time flowing logs from server:
![consolelogs](https://github.com/user-attachments/assets/c80ffcfa-6a88-473f-b077-4ae04c1cb8f8)
- Real-time logs via websocket from API.
- Here we can see that Chunky was initiated automatically from server creation so, before you know it, your server's world will render chunks instantly.


Send RCON commands to server:
![rconcommand](https://github.com/user-attachments/assets/8df4604a-e534-4b8f-b02f-0478e1ccf180)


SFTP into server over FRP tunnel:
![sftpoutput](https://github.com/user-attachments/assets/2365cabd-4eba-4f06-bcaa-a54cc2b1195b)
- Automatic SFTP configuration and deployment.
- Uses a helm chart to deploy FRP client with programmatically templated values.


Delete a server:
![delete](https://github.com/user-attachments/assets/bc72f405-66ed-4d48-bd3f-e5bea96fd5ab)


And more!

---
## Architecture
<img width="510" height="436" alt="mc-auto drawio (1)" src="https://github.com/user-attachments/assets/01bf5a65-a59e-484b-b8a0-704b956bd327" />


## Tech Stack
| Technology             | Purpose                       |
| ---------------------- | ----------------------------- |
| **Python (FastAPI)**   | REST API backend              |
| **Go (Cobra)**         | CLI for API interaction       |
| **Helm**               | Kubernetes package management |
| **Jinja2**             | Dynamic Helm chart generation |
| **Kubernetes**         | Container orchestration       |
| **Cloudflare API**     | DNS automation                |
| **Docker**             | Containerization              |
| **GitHub Actions**     | CI/CD pipelines               |
| **PostgreSQL / MySQL** | Persistent metadata storage   |

---
## Getting Started

### Prerequisites
- Kubernetes cluster
- Domain name
- Google Account
- VPS
- Helm installed
- Docker installed
- Python
- Go
- Cloudflare API token with DNS edit permissions
- Unifi Dream Machine Pro with API access
	- (OPNsense functionality coming soon)

### Limitations
- The templated helm values for each Minecraft deployment use local-path at this moment. If you need HA, you'll have to clone the repo and make that config tweak.
- 

---
### Deployment
1. Obtain a domain name and create a DNS record for your API
	1. Cloudflare is the only DNS service currently supported
2. Create a project in Google Cloud and create/configure an OAuth Client
3. Create admin namespace to deploy the DB and API
4. Deploy PostgresSQL DB
	1. I used bitnami/postgres with the following as an example values.yaml:
		```yaml
		auth:
		  postgresPassword: password
		  username: admin
		  password: password
		  database: minecraftsaas
		
		primary:
		  persistence:
		    enabled: true
		    size: 10Gi
		    storageClass: "local-path"
		    accessModes:
		      - ReadWriteOnce
		
		metrics:
		  enabled: true
		
		resources:
		  requests:
		    memory: 512Mi
		    cpu: 250m
		  limits:
		    memory: 1Gi
		    cpu: 500m
		```
  	2. Then initialize the DB with this sql script:
    	```sql
		-- === DROP TABLES (in reverse dependency order) ===
		DROP TABLE IF EXISTS AuthTokens;
		DROP TABLE IF EXISTS Servers;
		DROP TABLE IF EXISTS Users;
		
		-- === USERS TABLE ===
		CREATE TABLE Users (
		    user_id INT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
		    username TEXT UNIQUE NOT NULL,
		    email TEXT UNIQUE NOT NULL,
		    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
		);
		
		-- === AUTH TOKENS TABLE ===
		CREATE TABLE AuthTokens (
		    token_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
		    user_id INT REFERENCES Users(user_id) ON DELETE CASCADE,
		    token_hash TEXT NOT NULL,
		    expiration_date TIMESTAMP NOT NULL,
		    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
		);
		
		-- Add index on token hash for quick lookup
		CREATE INDEX idx_authtokens_tokenhash ON AuthTokens(token_hash);
		
		-- === SERVERS TABLE ===
		CREATE TABLE Servers (
		    server_id INT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY, 
		    user_id INT REFERENCES Users(user_id) ON DELETE CASCADE,
		    name TEXT NOT NULL,
		    status TEXT NOT NULL,
		    cpu_resource TEXT NOT NULL,
		    ram_resource TEXT NOT NULL,
		    initial_modpack TEXT,
		    mod_link TEXT,
		    difficulty TEXT,
		    gamemode TEXT,
		    initial_motd TEXT,
		    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
		);
		
		-- Optional: Index by user_id for dashboard queries
		CREATE INDEX idx_servers_userid ON Servers(user_id);
		```
1. Deploy VPS with Fast Reverse Proxy
2. View Helm chart and create/deploy Kubernetes API Env Secret
	1. The secret can be created like this:
		```bash
		kubectl create secret generic api-env -n admin-ns \
		  --from-literal=zone_id="1a2b3c4d5e6f7g8h9i0j123456789abc" \
		  --from-literal=cloudflare_api_token="cf_example_token_1234567890" \
		  --from-literal=cloudflare_account_id="abcdef1234567890abcdef1234567890" \
		  --from-literal=unifi_api_key="uFiEXAMPLeKey0987654321abcdef" \
		  --from-literal=frpc_token="frpSecretToken123456789" \
		  --from-literal=ip_list="10.0.0.11,10.0.0.12,10.0.0.13" \
		  --from-literal=wan_ip="203.0.113.45" \
		  --from-literal=db_host="10.0.0.20" \
		  --from-literal=db_name="minecraft_platform" \
		  --from-literal=db_user="platformuser" \
		  --from-literal=db_password="SuperSecretPass123!" \
		  --from-literal=db_port="5432" \
		  --from-literal=GOOGLE_CLIENT_ID="123456789012-abcdefghijklmno.apps.googleusercontent.com" \
		  --from-literal=GOOGLE_CLIENT_SECRET="GOCSPX-ExampleSecretKey12345" \
		  --from-literal=gateway_ip="10.0.0.1" \
		  --from-literal=frp_ip="198.51.100.77" \
		  --from-literal=domain_name="example.dev" \
		  --from-literal=curseforge_api_key="asdfasdfasdf"
		```
		1. `ip_list` being a list of your K3S nodes (one is chosen at random for port forwards).
3. Create kubernetes service account for the API to use to deploy K8S resources
	1. An example (that you shouldn't use because it's cluster-wide admin privileges) is this:
		```yaml
		apiVersion: v1
		kind: ServiceAccount
		metadata:
		  name: api-sa
		  namespace: admin-ns
		---
		apiVersion: rbac.authorization.k8s.io/v1
		kind: ClusterRoleBinding
		metadata:
		  name: api-sa-admin
		roleRef:
		  apiGroup: rbac.authorization.k8s.io
		  kind: ClusterRole
		  name: cluster-admin
		subjects:
		- kind: ServiceAccount
		  name: api-sa
		  namespace: admin-ns
		```
4. Create values.yaml
	1. There is a TLS within the ingress block and a TLS outside of it. The latter is for the SSL cert secret used in Uvicorn from previous testing. I plan to write a more dynamic entrypoint.sh file to allow TLS termination within Uvicorn itself if you wanted to tunnel the API with FRP, but for now you should terminate TLS at the ingress.
	2. The following endpoints can be used with the liveness and readiness probes respectively:
		  ```python
	      @router.get("/api/v1/healthz")
	      def health_check():
	          return {"status": "ok"}
	
	      @router.get("/api/v1/readyz")
	      def ready_check():
	          conn = du.connect_to_db()
	          if conn:
	              conn.cursor().execute("SELECT 1")
	              return {"status": "ready"}
	          return HTTPException(status_code=503, detail="db unavailable")
	      ```
	3. Allocate at least 512 MB of memory to the API deployment. Under lower limits, certain subprocesses may exceed the available memory and cause the container to restart.
5. Install Helm chart and deploy a release
	1. `helm install mc-auto-api oci://ghcr.io/cogitativejacob/mc-auto/mc-auto --version 0.1.0 -n admin-ns -f values.yaml` (in helm 3.8+)
6. Clone repo and CD into `mc-auto`
7. Export the "API_URL" Environment variable
	1. `export API_URL="localhost:8000/api/v1/` (Needs this format exactly because the Go CLI will append this to "wss" and "https")
8. Run `go run main.go` to see the possible CLI actions
9. Have fun deploying and administering your servers!
