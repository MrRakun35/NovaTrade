#!/usr/bin/env bash
# NovaTrade one-click launcher for macOS (start | update | stop)
set -euo pipefail

ACTION="${1:-start}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
cd "$ROOT_DIR"

REPO_ZIP_URL="https://github.com/MrRakun35/NovaTrade/archive/refs/heads/main.zip"
APP_URL="http://127.0.0.1:8888/"

# Ensure common Homebrew / Docker Desktop paths are in PATH when launched from Finder.
export PATH="/usr/local/bin:/opt/homebrew/bin:/Applications/Docker.app/Contents/Resources/bin:$HOME/.docker/bin:$PATH"

info()  { printf "\033[1;32m[NovaTrade]\033[0m %s\n" "$*"; }
warn()  { printf "\033[1;33m[NovaTrade]\033[0m %s\n" "$*"; }
error() { printf "\033[1;31m[NovaTrade HATA]\033[0m %s\n" "$*"; }

pause_on_exit() {
  echo ""
  read -r -p "Kapatmak icin Enter tusuna basin..." _ || true
}

rand_hex() {
  local bytes="${1:-24}"
  if command -v openssl >/dev/null 2>&1; then
    openssl rand -hex "$bytes"
  else
    LC_ALL=C tr -dc 'a-f0-9' </dev/urandom | head -c $((bytes * 2))
  fi
}

set_env_key() {
  local file="$1" key="$2" val="$3"
  local tmp
  tmp="$(mktemp)"
  awk -v k="$key" -v v="$val" '
    BEGIN { done = 0 }
    $0 ~ "^[[:space:]]*" k "=" {
      if (!done) { print k "=" v; done = 1 }
      next
    }
    { print }
    END { if (!done) print k "=" v }
  ' "$file" > "$tmp"
  cat "$tmp" > "$file"
  rm -f "$tmp"
}

get_env_key() {
  local file="$1" key="$2"
  grep -E "^[[:space:]]*${key}=" "$file" 2>/dev/null | tail -n 1 | cut -d'=' -f2- | tr -d '"' | tr -d "'" | xargs || true
}

ensure_docker() {
  if ! command -v docker >/dev/null 2>&1; then
    error "Docker Desktop kurulu degil."
    warn "Docker Desktop indirme sayfasi aciliyor..."
    open "https://www.docker.com/products/docker-desktop/" || true
    warn "Docker Desktop kurduktan sonra NovaTrade'i tekrar acin."
    pause_on_exit
    exit 1
  fi

  if ! docker info >/dev/null 2>&1; then
    info "Docker Desktop baslatiliyor, lutfen bekleyin..."
    if [ -d "/Applications/Docker.app" ]; then
      open -a Docker || true
    elif [ -d "/Applications/OrbStack.app" ]; then
      open -a OrbStack || true
    fi
    local i
    for i in $(seq 1 45); do
      if docker info >/dev/null 2>&1; then
        break
      fi
      printf "."
      sleep 2
    done
    echo ""
    if ! docker info >/dev/null 2>&1; then
      error "Docker Desktop 90 saniye icinde hazir olmadi. Lutfen Docker Desktop'i acip tekrar deneyin."
      pause_on_exit
      exit 1
    fi
  fi
  info "Docker hazir."
}

ensure_env() {
  local created=0
  if [ ! -f "$ROOT_DIR/.env" ]; then
    info "Ilk kurulum: .env dosyasi olusturuluyor..."
    cp "$ROOT_DIR/.env.example" "$ROOT_DIR/.env"
    chmod 600 "$ROOT_DIR/.env" || true
    created=1
  fi

  local secret cred_key pg_pass redis_pass celery_pass admin_user
  secret="$(get_env_key "$ROOT_DIR/.env" "SECRET_KEY")"
  if [ -z "$secret" ] || [ "$secret" = "quantdinger-secret-key-change-me" ]; then
    set_env_key "$ROOT_DIR/.env" "SECRET_KEY" "$(rand_hex 32)"
  fi

  cred_key="$(get_env_key "$ROOT_DIR/.env" "CREDENTIAL_ENCRYPTION_KEY")"
  if [ -z "$cred_key" ]; then
    set_env_key "$ROOT_DIR/.env" "CREDENTIAL_ENCRYPTION_KEY" "$(rand_hex 32)"
  fi

  pg_pass="$(get_env_key "$ROOT_DIR/.env" "POSTGRES_PASSWORD")"
  if [ -z "$pg_pass" ]; then
    set_env_key "$ROOT_DIR/.env" "POSTGRES_PASSWORD" "$(rand_hex 20)"
  fi

  redis_pass="$(get_env_key "$ROOT_DIR/.env" "REDIS_PASSWORD")"
  if [ -z "$redis_pass" ]; then
    set_env_key "$ROOT_DIR/.env" "REDIS_PASSWORD" "$(rand_hex 20)"
  fi

  celery_pass="$(get_env_key "$ROOT_DIR/.env" "CELERY_REDIS_PASSWORD")"
  if [ -z "$celery_pass" ]; then
    set_env_key "$ROOT_DIR/.env" "CELERY_REDIS_PASSWORD" "$(rand_hex 20)"
  fi

  if [ "$created" = "1" ]; then
    set_env_key "$ROOT_DIR/.env" "ADMIN_USER" "NovaTrade"
    set_env_key "$ROOT_DIR/.env" "QD_SANDBOX_ALLOW_NO_LANDLOCK" "true"
    set_env_key "$ROOT_DIR/.env" "ENABLED_TRADING_VENUES" "alpaca,ibkr,tiger,webull,forthright,binance,okx,bybit,bitget,gate,htx,hyperliquid,aster,rota"
    info "Ilk kurulum ayarlari tamamlandi (Varsayilan kullanici: NovaTrade)."
  fi
}

wait_for_app() {
  info "NovaTrade servislerinin hazir olmasi bekleniyor..."
  local i
  for i in $(seq 1 60); do
    if curl -fsS --max-time 2 "http://127.0.0.1:8888/health" >/dev/null 2>&1 \
      && curl -fsS --max-time 2 "http://127.0.0.1:8888/api/health" >/dev/null 2>&1; then
      echo ""
      return 0
    fi
    printf "."
    sleep 2
  done
  echo ""
  return 1
}

open_browser() {
  /usr/bin/open "$APP_URL" >/dev/null 2>&1 || open "$APP_URL" >/dev/null 2>&1 || true
}

do_start() {
  echo "============================================"
  echo "         NovaTrade Baslatiliyor..."
  echo "============================================"
  ensure_docker
  ensure_env

  if docker image inspect quantdinger-backend:local >/dev/null 2>&1; then
    info "Servisler baslatiliyor..."
    docker compose up -d
  else
    info "Ilk acilis: Backend imaji hazirlaniyor (1-3 dakika surebilir)..."
    docker compose up -d --build
  fi

  if wait_for_app; then
    info "NovaTrade hazir! Tarayici aciliyor: $APP_URL"
    open_browser
  else
    warn "Servisler hala aciliyor olabilir. Tarayicida su adresi kontrol edin: $APP_URL"
    open_browser
  fi
}

do_update() {
  echo "============================================"
  echo "         NovaTrade Guncelleniyor..."
  echo "============================================"
  ensure_docker

  if [ -d "$ROOT_DIR/.git" ] && command -v git >/dev/null 2>&1; then
    info "GitHub'dan son guncellemeler cekiliyor..."
    git pull --ff-only origin main || {
      error "Git guncellemesi yerel degisiklikler nedeniyle durdu. Lutfen 'git status' kontrol edin."
      pause_on_exit
      exit 1
    }
  else
    info "GitHub'dan en guncel surum indiriliyor (.env ayarlariniz korunur)..."
    local tmp_dir zip_file extracted
    tmp_dir="$(mktemp -d)"
    zip_file="$tmp_dir/novatrade.zip"
    curl -fsSL "$REPO_ZIP_URL" -o "$zip_file"
    unzip -q "$zip_file" -d "$tmp_dir"
    extracted="$(find "$tmp_dir" -mindepth 1 -maxdepth 1 -type d | head -n 1)"
    if [ -n "$extracted" ] && [ -d "$extracted" ]; then
      rsync -a --exclude='.env' --exclude='.git' "$extracted/" "$ROOT_DIR/"
    fi
    rm -rf "$tmp_dir"
  fi

  chmod +x "$ROOT_DIR"/NovaTrade-*.command "$ROOT_DIR"/scripts/launcher/novatrade-mac.sh "$ROOT_DIR"/NovaTrade.app/Contents/MacOS/NovaTrade 2>/dev/null || true
  ensure_env

  info "Guncel servisler derlenip yeniden baslatiliyor (verileriniz korunur)..."
  docker compose up -d --build

  if wait_for_app; then
    info "Guncelleme tamamlandi! Tarayici aciliyor: $APP_URL"
    open_browser
  else
    warn "Guncelleme tamamlandi, servisler aciliyor: $APP_URL"
    open_browser
  fi
}

do_stop() {
  echo "============================================"
  echo "         NovaTrade Durduruluyor..."
  echo "============================================"
  ensure_docker
  docker compose down
  info "NovaTrade guvenle durduruldu (veritabaniniz ve ayarlariniz korundu)."
}

case "$ACTION" in
  start)  do_start ;;
  update) do_update ;;
  stop)   do_stop ;;
  *)
    error "Bilinmeyen komut: $ACTION (kullanim: start | update | stop)"
    exit 1
    ;;
esac

pause_on_exit
