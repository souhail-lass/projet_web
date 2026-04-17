# Configuration Schema – config.yaml

All application configuration is stored in `config.yaml` at the project root.

## Structure

```yaml
email:
  smtp_host: string      # SMTP server hostname
  smtp_port: integer     # SMTP port (587 for TLS)
  expediteur: string     # Sender email address
  mot_de_passe: string   # App password (not login password)
  destinataire: string   # Default violation alert recipient (B1)

database:
  chemin: string         # Relative path to SQLite DB file

donnees:
  url: string            # CSV download URL for Montréal open data

application:
  base_url: string       # Public base URL used in E4 unsubscribe emails

twitter:
  api_key: string        # Twitter API v2 key (B2)
  api_secret: string     # Twitter API v2 secret
  access_token: string   # OAuth access token
  access_token_secret: string  # OAuth access token secret

auth:
  utilisateur: string    # Basic Auth username for D4 protected routes
  mot_de_passe: string   # Basic Auth password for D4 protected routes

flask:
  secret_key: string     # Flask session secret key
  debug: boolean         # Enable Flask debug mode
```

## Notes

- Never commit real credentials to version control
- Use environment variables to override in production (F1)
- The `auth` section credentials are used for D4 Basic Auth:
  - Username: `admin` (default)
  - Password: `admin123` (default)
  - Change before deploying to production
