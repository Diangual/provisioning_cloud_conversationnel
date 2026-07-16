# <#
#   Lancement "propre" du projet : Chatbot -> n8n -> Agent -> AWS.

#   Ce script amene toute la stack en une commande :
#     1. Demarre n8n (docker compose) s'il n'est pas deja lance.
#     2. Cree les venvs Python + installe les dependances si absents (agent, chatbot).
#     3. Initialise les .env depuis les .env.example si absents (et previent).
#     4. Demarre l'agent (:8088) et le chatbot (:8090), verifie leur sante.
#     5. Ouvre l'UI de chat.

#   Il NE fait PAS (etapes ponctuelles, secrets requis -- voir docs/SETUP_E2E.md) :
#     - remplir les secrets dans les .env (ANTHROPIC_API_KEY, AWS_*, dispatch URL) ;
#     - deployer/activer le workflow 0006 dans n8n (scripts/n8n_deploy_workflow.py).

#   Usage :
#     powershell -ExecutionPolicy Bypass -File scripts\run_e2e.ps1
#     powershell -ExecutionPolicy Bypass -File scripts\run_e2e.ps1 -N8nDir D:\n8n -NoBrowser
# #>

# param(
#   [string]$N8nDir = "C:\n8n",
#   [switch]$NoBrowser
# )

# $ErrorActionPreference = "Stop"
# $root  = Split-Path -Parent $PSScriptRoot
# $agent = Join-Path $root "provisioning-agent"
# $chat  = Join-Path $root "chatbot"
# $script:missingSecrets = @()

# function Test-Health($url) {
#   try { return (Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 4).StatusCode -eq 200 }
#   catch { return $false }
# }

# function Wait-Health($url, $name, $tries = 45) {
#   for ($i = 1; $i -le $tries; $i++) {
#     if (Test-Health $url) { Write-Host "  [OK] $name pret ($url)" -ForegroundColor Green; return $true }
#     Start-Sleep -Milliseconds 1000
#   }
#   Write-Host "  [KO] $name n'a pas repondu sur $url" -ForegroundColor Red
#   return $false
# }

# function Ensure-PyEnv($dir, $name) {
#   $py = Join-Path $dir ".venv\Scripts\python.exe"
#   if (-not (Test-Path $py)) {
#     Write-Host "  [..] Creation du venv $name + dependances..." -ForegroundColor Yellow
#     python -m venv (Join-Path $dir ".venv")
#     & $py -m pip install --quiet --upgrade pip
#     & $py -m pip install --quiet -r (Join-Path $dir "requirements.txt")
#     Write-Host "  [OK] venv $name pret" -ForegroundColor Green
#   }
#   return $py
# }

# function Ensure-DotEnv($dir, $name, $placeholders) {
#   $envf = Join-Path $dir ".env"
#   if (-not (Test-Path $envf)) {
#     Copy-Item (Join-Path $dir ".env.example") $envf
#     Write-Host "  [!] $name/.env cree depuis .env.example -- A RENSEIGNER (secrets)." -ForegroundColor Yellow
#     $script:missingSecrets += "$name/.env"
#     return
#   }
#   $content = Get-Content $envf -Raw
#   foreach ($ph in $placeholders) {
#     if ($content.Contains($ph)) {
#       Write-Host "  [!] $name/.env contient encore un gabarit ($ph)." -ForegroundColor Yellow
#       $script:missingSecrets += "$name/.env ($ph)"
#     }
#   }
# }

# function Start-App($dir, $py, $port, $name) {
#   if (Test-Health "http://127.0.0.1:$port/healthz") {
#     Write-Host "  [OK] $name deja lance (port $port)" -ForegroundColor Green
#     return
#   }
#   $cmd = "Set-Location '$dir'; & '$py' -m uvicorn app.main:app --port $port --host 127.0.0.1"
#   Start-Process powershell -ArgumentList "-NoExit", "-Command", $cmd
#   Wait-Health "http://127.0.0.1:$port/healthz" $name | Out-Null
# }

# Write-Host "== Lancement de la stack : Chatbot -> n8n -> Agent ==" -ForegroundColor Cyan

# # 1) n8n (Docker)
# Write-Host "`n[1/4] n8n (Docker)..."
# $n8nUp = docker ps --filter "name=n8n-n8n-1" --format "{{.Names}}" 2>$null
# if ($n8nUp) {
#   Write-Host "  [OK] conteneur n8n deja actif" -ForegroundColor Green
# } else {
#   $compose = Join-Path $N8nDir "docker-compose.yml"
#   if (Test-Path $compose) {
#     Write-Host "  [..] docker compose up -d ($compose)..." -ForegroundColor Yellow
#     docker compose -f $compose up -d | Out-Null
#     Wait-Health "http://localhost:5678/healthz" "n8n" | Out-Null
#   } else {
#     Write-Host "  [!] n8n absent et compose introuvable ($compose). Lance-le, ou passe -N8nDir." -ForegroundColor Yellow
#   }
# }

# # 2) Environnements Python
# Write-Host "`n[2/4] Environnements Python..."
# $agentPy = Ensure-PyEnv $agent "agent"
# $chatPy  = Ensure-PyEnv $chat  "chatbot"

# # 3) Fichiers .env
# Write-Host "`n[3/4] Configuration (.env)..."
# Ensure-DotEnv $agent "provisioning-agent" @()
# Ensure-DotEnv $chat  "chatbot" @("sk-ant-...", "<ton-n8n>")

# # 4) Services applicatifs
# Write-Host "`n[4/4] Services applicatifs..."
# Start-App $agent $agentPy 8088 "agent"
# Start-App $chat  $chatPy  8090 "chatbot"

# # Bilan
# Write-Host "`n== Bilan ==" -ForegroundColor Cyan
# $urls = @{ "n8n" = "http://localhost:5678/healthz"; "agent" = "http://127.0.0.1:8088/healthz"; "chatbot" = "http://127.0.0.1:8090/healthz" }
# foreach ($name in @("n8n", "agent", "chatbot")) {
#   if (Test-Health $urls[$name]) {
#     Write-Host "  [OK] $name" -ForegroundColor Green
#   } else {
#     Write-Host "  [KO] $name" -ForegroundColor Red
#   }
# }

# if ($script:missingSecrets.Count -gt 0) {
#   Write-Host "`n[!] Secrets / config a completer :" -ForegroundColor Yellow
#   foreach ($m in $script:missingSecrets) { Write-Host "    - $m" -ForegroundColor Yellow }
# }

# Write-Host "`nRappels ponctuels (voir docs/SETUP_E2E.md) :" -ForegroundColor DarkGray
# Write-Host "  - Workflow 0006 actif dans n8n ? sinon : scripts\n8n_deploy_workflow.py" -ForegroundColor DarkGray
# Write-Host "  - Apply reel : AGENT_ALLOW_APPLY=true + backend de state S3 dans provisioning-agent\.env" -ForegroundColor DarkGray

# Write-Host "`n== UI de chat : http://localhost:8090 ==" -ForegroundColor Cyan
# if (-not $NoBrowser) { Start-Process "http://localhost:8090" }




<#
  Lancement "propre" du projet : Chatbot -> n8n -> Agent -> AWS.

  Ce script amene toute la stack en une commande :
    1. Demarre n8n (docker compose) s'il n'est pas deja lance.
    2. Cree les venvs Python + installe les dependances si absents (agent, chatbot).
    3. Initialise les .env depuis les .env.example si absents (et previent).
    4. Demarre l'agent (:8088) et le chatbot (:8090), verifie leur sante.
    5. Ouvre l'UI de chat.

  Il NE fait PAS (etapes ponctuelles, secrets requis -- voir docs/SETUP_E2E.md) :
    - remplir les secrets dans les .env (MISTRAL_API_KEY ou ANTHROPIC_API_KEY, AWS_*, dispatch URL) ;
    - deployer/activer le workflow 0006 dans n8n (scripts/n8n_deploy_workflow.py).

  Usage :
    powershell -ExecutionPolicy Bypass -File scripts\run_e2e.ps1
    powershell -ExecutionPolicy Bypass -File scripts\run_e2e.ps1 -N8nDir D:\n8n -NoBrowser
#>

<#
  Lancement "propre" du projet : Chatbot -> n8n -> Agent -> AWS.

  Ce script amene toute la stack en une commande :
    1. Demarre n8n (docker compose) s'il n'est pas deja lance.
    2. Cree les venvs Python + installe les dependances si absents (agent, chatbot).
    3. Initialise les .env depuis les .env.example si absents (et previent).
    4. Demarre l'agent (:8088) et le chatbot (:8090), verifie leur sante.
    5. Ouvre l'UI de chat.

  Il NE fait PAS (etapes ponctuelles, secrets requis -- voir docs/SETUP_E2E.md) :
    - remplir les secrets dans les .env (MISTRAL_API_KEY ou ANTHROPIC_API_KEY, AWS_*, dispatch URL) ;
    - deployer/activer le workflow 0006 dans n8n (scripts/n8n_deploy_workflow.py).

  Usage :
    powershell -ExecutionPolicy Bypass -File scripts\run_e2e.ps1
    powershell -ExecutionPolicy Bypass -File scripts\run_e2e.ps1 -N8nDir D:\n8n -NoBrowser
    powershell -ExecutionPolicy Bypass -File scripts\run_e2e.ps1 -Verbose
#>

<#
  Lancement "propre" du projet : Chatbot -> n8n -> Agent -> AWS.

  Ce script amene toute la stack en une commande :
    1. Demarre n8n (docker compose) s'il n'est pas deja lance.
    2. Cree les venvs Python + installe les dependances si absents (agent, chatbot).
    3. Initialise les .env depuis les .env.example si absents (et previent).
    4. Demarre l'agent (:8088) et le chatbot (:8090), verifie leur sante.
    5. Ouvre l'UI de chat.

  Il NE fait PAS (etapes ponctuelles, secrets requis -- voir docs/SETUP_E2E.md) :
    - remplir les secrets dans les .env (MISTRAL_API_KEY ou ANTHROPIC_API_KEY, AWS_*, dispatch URL) ;
    - deployer/activer le workflow 0006 dans n8n (scripts/n8n_deploy_workflow.py).

  Usage :
    powershell -ExecutionPolicy Bypass -File scripts\run_e2e.ps1
    powershell -ExecutionPolicy Bypass -File scripts\run_e2e.ps1 -N8nDir D:\n8n -NoBrowser
    powershell -ExecutionPolicy Bypass -File scripts\run_e2e.ps1 -Verbose
#>

param(
  [string]$N8nDir = "C:\n8n",
  [switch]$NoBrowser,
  [switch]$Verbose
)

$ErrorActionPreference = "Stop"
$root  = Split-Path -Parent $PSScriptRoot
$agent = Join-Path $root "provisioning-agent"
$chat  = Join-Path $root "chatbot"
$script:missingSecrets = @()

# Fonction pour afficher des messages de débogage
function Write-DebugInfo($message) {
  if ($Verbose) {
    Write-Host "  [DEBUG] $message" -ForegroundColor Cyan
  }
}

function Test-Health($url) {
  try { return (Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 4).StatusCode -eq 200 }
  catch { return $false }
}

function Wait-Health($url, $name, $tries = 45) {
  Write-DebugInfo "Attente de $name sur $url..."
  for ($i = 1; $i -le $tries; $i++) {
    if (Test-Health $url) { 
      Write-Host "  [OK] $name pret ($url)" -ForegroundColor Green
      return $true 
    }
    Start-Sleep -Milliseconds 1000
    if ($i % 10 -eq 0) { Write-Host "  [..] Attente de $name... ($i/$tries)" -ForegroundColor DarkGray }
  }
  Write-Host "  [KO] $name n'a pas repondu sur $url" -ForegroundColor Red
  return $false
}

function Ensure-PyEnv($dir, $name) {
  $venvDir = Join-Path $dir ".venv"
  $py = Join-Path $venvDir "Scripts\python.exe"
  
  if (-not (Test-Path $py)) {
    Write-Host "  [..] Creation du venv $name + dependances..." -ForegroundColor Yellow
    python -m venv $venvDir
    & $py -m pip install --quiet --upgrade pip
    & $py -m pip install --quiet -r (Join-Path $dir "requirements.txt")
    Write-Host "  [OK] venv $name pret" -ForegroundColor Green
  } else {
    Write-DebugInfo "venv $name deja present"
  }
  
  # Vérifier que mistralai est bien installé avec le bon chemin d'import
  # Le SDK Mistral a changé sa structure : l'import correct est from mistralai.client.sdk import Mistral
  $check = & $py -c "from mistralai.client.sdk import Mistral; print('OK')" 2>$null
  if ($check -ne "OK") {
    Write-Host "  [..] Installation de mistralai dans $name..." -ForegroundColor Yellow
    & $py -m pip install --quiet --force-reinstall mistralai
    # On vérifie une nouvelle fois
    $check = & $py -c "from mistralai.client.sdk import Mistral; print('OK')" 2>$null
    if ($check -eq "OK") {
      Write-Host "  [OK] mistralai installe dans $name" -ForegroundColor Green
    } else {
      Write-Host "  [WARN] mistralai toujours non fonctionnel dans $name" -ForegroundColor Yellow
    }
  } else {
    Write-DebugInfo "mistralai OK dans $name"
  }
  
  return $py
}

function Ensure-DotEnv($dir, $name, $placeholders) {
  $envf = Join-Path $dir ".env"
  if (-not (Test-Path $envf)) {
    $example = Join-Path $dir ".env.example"
    if (Test-Path $example) {
      Copy-Item $example $envf
      Write-Host "  [!] $name/.env cree depuis .env.example -- A RENSEIGNER (secrets)." -ForegroundColor Yellow
      $script:missingSecrets += "$name/.env"
    } else {
      Write-Host "  [!] $name/.env.example absent. Creez le manuellement." -ForegroundColor Yellow
    }
    return
  }
  $content = Get-Content $envf -Raw
  foreach ($ph in $placeholders) {
    if ($content.Contains($ph)) {
      Write-Host "  [!] $name/.env contient encore un gabarit ($ph)." -ForegroundColor Yellow
      $script:missingSecrets += "$name/.env ($ph)"
    }
  }
}

function Start-App($dir, $py, $port, $name) {
  $healthUrl = "http://127.0.0.1:$port/healthz"
  
  if (Test-Health $healthUrl) {
    Write-Host "  [OK] $name deja lance (port $port)" -ForegroundColor Green
    return
  }
  
  # Vérifier que Python existe
  if (-not (Test-Path $py)) {
    Write-Host "  [KO] Python introuvable : $py" -ForegroundColor Red
    return
  }
  
  Write-DebugInfo "Lancement de $name avec : $py"
  Write-Host "  [..] Lancement de $name sur le port $port..." -ForegroundColor Yellow
  
  # Construction de la commande : on utilise Start-Process avec des guillemets correctement échappés
  $cmd = "& `"$py`" -m uvicorn app.main:app --port $port --host 127.0.0.1"
  $fullCmd = "Set-Location `"$dir`"; $cmd"
  
  Write-DebugInfo "Commande : $fullCmd"
  
  $process = Start-Process powershell -ArgumentList "-NoExit", "-Command", $fullCmd -PassThru
  
  # Attendre que le service soit prêt
  if (Wait-Health $healthUrl $name) {
    Write-Host "  [OK] $name lance (PID: $($process.Id))" -ForegroundColor Green
  } else {
    Write-Host "  [KO] $name n'a pas demarre correctement" -ForegroundColor Red
  }
}

# --- Main ---

Write-Host "== Lancement de la stack : Chatbot -> n8n -> Agent ==" -ForegroundColor Cyan
Write-Host "Répertoire racine : $root" -ForegroundColor DarkGray
if ($Verbose) { Write-Host "  [DEBUG] Mode verbose active" -ForegroundColor Cyan }

# 1) n8n (Docker)
Write-Host "`n[1/4] n8n (Docker)..."
$n8nUp = docker ps --filter "name=n8n-n8n-1" --format "{{.Names}}" 2>$null
if ($n8nUp) {
  Write-Host "  [OK] conteneur n8n deja actif" -ForegroundColor Green
} else {
  $compose = Join-Path $N8nDir "docker-compose.yml"
  if (Test-Path $compose) {
    Write-Host "  [..] docker compose up -d ($compose)..." -ForegroundColor Yellow
    docker compose -f $compose up -d | Out-Null
    Wait-Health "http://localhost:5678/healthz" "n8n" | Out-Null
  } else {
    Write-Host "  [!] n8n absent et compose introuvable ($compose). Lance-le, ou passe -N8nDir." -ForegroundColor Yellow
  }
}

# 2) Environnements Python
Write-Host "`n[2/4] Environnements Python..."
$agentPy = Ensure-PyEnv $agent "agent"
$chatPy  = Ensure-PyEnv $chat  "chatbot"

Write-DebugInfo "Agent Python : $agentPy"
Write-DebugInfo "Chatbot Python : $chatPy"

# 3) Fichiers .env
Write-Host "`n[3/4] Configuration (.env)..."
# Agent : placeholders pour AWS
Ensure-DotEnv $agent "provisioning-agent" @("VOTRE_ACCESS_KEY_ID", "VOTRE_SECRET_ACCESS_KEY")
# Chatbot : placeholders pour Mistral/Anthropic + dispatch
Ensure-DotEnv $chat "chatbot" @("MISTRAL_API_KEY", "ANTHROPIC_API_KEY", "<ton-n8n>", "sk-ant-")

# 4) Services applicatifs
Write-Host "`n[4/4] Services applicatifs..."
Start-App $agent $agentPy 8088 "agent"
Start-App $chat  $chatPy  8090 "chatbot"

# Bilan
Write-Host "`n== Bilan ==" -ForegroundColor Cyan
$urls = @{ "n8n" = "http://localhost:5678/healthz"; "agent" = "http://127.0.0.1:8088/healthz"; "chatbot" = "http://127.0.0.1:8090/healthz" }
$allOk = $true
foreach ($name in @("n8n", "agent", "chatbot")) {
  if (Test-Health $urls[$name]) {
    Write-Host "  [OK] $name" -ForegroundColor Green
  } else {
    Write-Host "  [KO] $name" -ForegroundColor Red
    $allOk = $false
  }
}

if ($script:missingSecrets.Count -gt 0) {
  Write-Host "`n[!] Secrets / config a completer :" -ForegroundColor Yellow
  foreach ($m in $script:missingSecrets) { Write-Host "    - $m" -ForegroundColor Yellow }
}

Write-Host "`nRappels ponctuels (voir docs/SETUP_E2E.md) :" -ForegroundColor DarkGray
Write-Host "  - Workflow 0006 actif dans n8n ? sinon : scripts\n8n_deploy_workflow.py" -ForegroundColor DarkGray
Write-Host "  - Apply reel : AGENT_ALLOW_APPLY=true + backend de state S3 dans provisioning-agent\.env" -ForegroundColor DarkGray
Write-Host "  - Choix du LLM : CHATBOT_MODEL_PROVIDER=mistral (ou claude) dans chatbot\.env" -ForegroundColor DarkGray

if ($allOk) {
  Write-Host "`n== UI de chat : http://localhost:8090 ==" -ForegroundColor Cyan
  if (-not $NoBrowser) { 
    try { Start-Process "http://localhost:8090" } catch { Write-Host "  [!] Impossible d'ouvrir le navigateur automatiquement." -ForegroundColor Yellow }
  }
} else {
  Write-Host "`n== Certains services ne sont pas disponibles. Verifiez les logs ci-dessus. ==" -ForegroundColor Red
}