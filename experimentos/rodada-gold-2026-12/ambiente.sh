# source ambiente.sh: variáveis comuns a todas as fases
export PLATAFORMA=${PLATAFORMA:?caminho do repositório studybuddy}
export PYTHONPATH="$PLATAFORMA/api:$PLATAFORMA/pesquisa:$(dirname "$(realpath "${BASH_SOURCE[0]}")")"
export DATABASE_URL=${DATABASE_URL:-postgresql://studybuddy:studybuddy@localhost:5434/rodada_gold_teste}
export OLLAMA_BASE_URL=http://127.0.0.1:11436 OLLAMA_HOST=http://127.0.0.1:11436
export AUDITORIA_ATIVA=false MLFLOW_TRACKING_URI= CREDENCIAIS_CHAVE=rodada-local-chave-de-teste-com-32-bytes
# Só para as fases com voz: ambiente do piper-tts, arquivo .onnx da voz e pasta do cache de áudio
export PIPER_PYTHON PIPER_VOZ VOZ_CACHE
