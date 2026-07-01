# 🎬 Automação de Vídeos — Curadoria Inteligente

Ferramenta de automação que baixa vídeos do YouTube, transcreve o áudio, identifica os melhores momentos usando IA (com 3 modos de análise intercambiáveis) e gera cortes editados automaticamente — incluindo Shorts prontos em formato vertical.

*Projeto iniciado em Janeiro/2026.*

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Platform](https://img.shields.io/badge/platform-Windows-lightgrey)
![Status](https://img.shields.io/badge/status-em%20desenvolvimento-yellow)

---

## 📖 Sobre o projeto

Diferente de uma automação simples de corte por tempo fixo, esta ferramenta faz uma **curadoria semântica** do conteúdo: divide a transcrição em blocos temáticos, detecta trocas de falante, e analisa cada bloco sob a ótica de um dos 3 modos de IA disponíveis para decidir quais trechos têm potencial de "corte médio" (narrativo) ou "short" (viral).

---

## ✨ Funcionalidades

- **Download automatizado** de vídeos do YouTube (via `yt-dlp`)
- **Transcrição com detecção de troca de falante**, usando Whisper
- **Segmentação semântica**: a transcrição é dividida em blocos temáticos coerentes (não apenas por tempo fixo), com tags semânticas extraídas automaticamente
- **3 modos de análise de conteúdo**, selecionáveis pelo usuário:
  - ⚡ **Regras** — heurísticas locais rápidas, sem dependência de IA externa (usa scores de coesão e "viralidade" calculados sobre o texto)
  - 🤖 **Gemini** — usa a API do Google Gemini para uma curadoria mais sofisticada
  - 🦙 **Llama3 (local)** — roda totalmente offline via [Ollama](https://ollama.com)
- **Dois formatos de saída**: Cortes médios (para edição manual) e Shorts (verticais 9:16, já prontos)
- **Modo Shorts "Pronto"**: já aplica corte vertical, identificação do falante principal e edições automáticas
- **Filtro por tempo**: processa apenas os primeiros N minutos do vídeo, útil para testes rápidos
- **Edições automáticas**: velocidade (1.3x), volume, espelhamento
- **Validação e filtro de cortes**: remove sobreposições e cortes de qualidade duvidosa antes de renderizar
- **Relatório inteligente** gerado ao final, com metadados de cada corte (tema, duração, score de coesão/viralidade)
- **Desligamento automático do PC** ao final do processamento (opcional)

---

## 🗂️ Estrutura do projeto

```
video-automation-ai/
├── video_gui.py            # Interface gráfica (Tkinter)
├── video_processor_v2.py   # Motor: download, transcrição, análise e corte
├── requirements.txt
├── .gitignore
├── LICENSE
└── README.md
```

Este projeto foi propositalmente mantido enxuto: `video_gui.py` é a única interface e depende exclusivamente de `video_processor_v2.py` — nenhum outro arquivo local é necessário para rodar.

---

## 🔧 Pré-requisitos

| Ferramenta | Uso | Obrigatório? |
|---|---|---|
| **FFmpeg** | Corte e codificação de vídeo | Sim |
| **Ollama** + modelo `llama3` | Modo de análise "Llama3 (Local)" | Só se for usar esse modo |
| **API Key do Google Gemini** | Modo de análise "Gemini" | Só se for usar esse modo |

Modo **Regras** funciona sem nenhuma das duas últimas dependências — é o mais simples pra rodar de imediato.

Se for usar o modo Llama3:
```bash
ollama pull llama3
```

Se for usar o modo Gemini, gere uma API key gratuita em https://aistudio.google.com/app/apikey (a própria interface do programa tem um link direto pra isso).

---

## 🚀 Instalação

```bash
# 1. Clone o repositório
git clone https://github.com/inoxsildet-arch/video-automation-ai.git
cd video-automation-ai

# 2. Crie e ative um ambiente virtual
python -m venv venv
venv\Scripts\activate          # Windows

# 3. Instale as dependências
python -m pip install -r requirements.txt

# 4. Execute
python video_gui.py
```

---

## 🎬 Como usar

1. Cole a URL do vídeo do YouTube
2. (Opcional) Marque "Apenas primeiros X minutos" para testar rapidamente antes de processar o vídeo inteiro
3. Escolha o **Modo Shorts**: Padrão (horizontal) ou Pronto (vertical 9:16, já editado)
4. Escolha o **Modo de análise**: Regras, Gemini ou Llama3
5. Se for usar Gemini, cole sua API Key
6. Marque as opções de edição desejadas (velocidade, volume, espelhamento)
7. Clique em **🚀 PROCESSAR VÍDEO**
8. Acompanhe pelo log em tempo real
9. Ao final, use **📂 Abrir Pasta** para acessar os cortes gerados

---

## 🧠 Como funciona o pipeline

```
URL do YouTube
      │
      ▼
┌─────────────┐   ┌────────────────────────┐   ┌──────────────────┐   ┌───────────────┐
│  Download   │──▶│ Transcrição + detecção  │──▶│ Análise semântica │──▶│ Corte + edição │
│  (yt-dlp)   │   │ de falante (Whisper)    │   │ (Regras/Gemini/   │   │  avançada      │
│             │   │  + blocos temáticos     │   │      Llama3)      │   │                │
└─────────────┘   └────────────────────────┘   └──────────────────┘   └───────┬───────┘
                                                                                │
                                                                                ▼
                                                                   videos_processados/*.mp4
                                                                   + RELATORIO_COMPLETO.txt
```

---

## 🛣️ Limitações conhecidas / Roadmap

- [ ] Barra de progresso com percentual real (hoje é indeterminada durante boa parte do processo)
- [ ] Suporte a outras plataformas de vídeo além do YouTube
- [ ] Testes automatizados
- [ ] Empacotamento como executável standalone

---

## 🛠️ Stack técnica

`Python` · `Tkinter` · `yt-dlp` · `OpenAI Whisper` · `Google Gemini API` · `Ollama` · `FFmpeg`

---

## 📄 Licença

Distribuído sob a licença MIT. Veja [`LICENSE`](LICENSE) para mais detalhes.

---

## 👤 Autor

Desenvolvido por **Alexrecv** (também conhecido como **inoxsildet**) — especialista em infraestrutura de TI que utiliza Python e IA como ferramentas de automação.

[LinkedIn](https://www.linkedin.com/in/alexmdo/) · [GitHub](https://github.com/inoxsildet-arch)
