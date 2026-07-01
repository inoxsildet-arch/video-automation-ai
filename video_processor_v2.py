"""
Backend de Processamento v0.5
Com curadoria inteligente e modo shorts aprimorado

pip install yt-dlp openai-whisper google-generativeai
"""

import os
import json
import subprocess
import re
import time
from pathlib import Path
from datetime import datetime
from collections import defaultdict
import yt_dlp
import whisper
import google.generativeai as genai


class VideoProcessorV2:
    """Processador de vídeos com curadoria inteligente"""
    
    def __init__(self, callback=None):
        self.callback = callback
        self.whisper_model = None
        self.gemini_api_key = None
        self.process_start_time = None
        self.process_end_time = None
        
    def log(self, msg):
        if self.callback:
            self.callback(msg)
        else:
            print(msg)
    
    def set_gemini_key(self, api_key):
        """Configura API key do Gemini"""
        self.gemini_api_key = api_key
        if api_key:
            genai.configure(api_key=api_key)
    
    def start_process_timer(self):
        """Registra início do processamento"""
        self.process_start_time = time.time()
        self.log(f"⏱️  Processamento iniciado em: {datetime.now().strftime('%H:%M:%S')}")
    
    def end_process_timer(self):
        """Registra fim do processamento"""
        self.process_end_time = time.time()
        total_seconds = self.process_end_time - self.process_start_time
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        
        self.log(f"⏱️  Processamento finalizado em: {datetime.now().strftime('%H:%M:%S')}")
        self.log(f"⏱️  Tempo total: {int(hours)}h {int(minutes)}m {int(seconds)}s")
    
    def download_video(self, url, workspace="./videos_processados"):
        """PASSO 1: Download com nome inteligente"""
        self.start_process_timer()
        
        self.log("\n" + "="*60)
        self.log("📥 PASSO 1: DOWNLOAD")
        self.log("="*60)
        
        # Obtém informações
        with yt_dlp.YoutubeDL({'quiet': True}) as ydl:
            info = ydl.extract_info(url, download=False)
        
        title = info.get('title', 'video')
        duration_sec = info.get('duration', 0)
        
        # Formata duração para o nome da pasta
        if duration_sec >= 3600:
            duration_str = f"{duration_sec//3600}h {(duration_sec%3600)//60}m"
        elif duration_sec >= 60:
            duration_str = f"{duration_sec//60}m {duration_sec%60}s"
        else:
            duration_str = f"{duration_sec}s"
        
        # Limpa e formata título
        clean_title = re.sub(r'[<>:"/\\|?*]', '', title)
        clean_title = re.sub(r'\s+', '_', clean_title)[:40]
        
        # Verifica se é "full" ou tem duração específica
        if duration_sec > 1800:  # Mais de 30 minutos
            duration_label = "full"
        else:
            duration_label = duration_str.replace(' ', '')
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        folder_name = f"{clean_title}_{duration_label}_{timestamp}"
        
        video_dir = Path(workspace) / folder_name
        video_dir.mkdir(parents=True, exist_ok=True)
        
        self.log(f"📁 {folder_name}")
        self.log(f"🎬 {title}")
        self.log(f"⏱️  Duração: {duration_str}")
        
        # Download
        ydl_opts = {
            'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            'outtmpl': str(video_dir / 'original.%(ext)s'),
            'quiet': True,
            'no_warnings': True,
        }
        
        self.log("\n⬇️  Baixando...")
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        
        # Encontra arquivo
        original_video = None
        for ext in ['.mp4', '.webm', '.mkv']:
            p = video_dir / f"original{ext}"
            if p.exists():
                original_video = p
                break
        
        if not original_video:
            raise FileNotFoundError("❌ Vídeo não encontrado!")
        
        # Salva metadados completos
        with open(video_dir / "metadados.txt", 'w', encoding='utf-8') as f:
            f.write(f"Título: {title}\n")
            f.write(f"URL: {url}\n")
            f.write(f"Duração total: {duration_str}\n")
            f.write(f"Data processamento: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Pasta: {folder_name}\n")
        
        return {
            'video_dir': video_dir,
            'original': original_video,
            'info': info,
            'duration_str': duration_str,
            'folder_name': folder_name
        }
    
    def transcribe_with_speaker_detection(self, video_path, video_dir):
        """Transcrição com detecção de falantes"""
        self.log("\n" + "="*60)
        self.log("🎤 PASSO 2: TRANSCRIÇÃO AVANÇADA")
        self.log("="*60)
        
        if not self.whisper_model:
            self.log("🔄 Carregando Whisper...")
            self.whisper_model = whisper.load_model("base")
            self.log("✅ Whisper carregado!")
        
        self.log("\n🔄 Transcrevendo com detecção de palavras...")
        
        result = self.whisper_model.transcribe(
            str(video_path),
            word_timestamps=True,
            language='pt',
            verbose=False
        )
        
        # Tenta detectar mudanças de falante (heurística simples)
        segments = self._detect_speaker_changes(result['segments'])
        
        # Divide em blocos semânticos
        semantic_blocks = self._create_semantic_blocks(segments, video_dir)
        
        self.log(f"✅ {len(semantic_blocks)} blocos semânticos criados!")
        
        return semantic_blocks
    
    def _detect_speaker_changes(self, segments):
        """Detecta possíveis mudanças de falante baseado em pausas"""
        for i, seg in enumerate(segments):
            seg['speaker'] = 'Falante_A'  # Placeholder
            if i > 0:
                gap = seg['start'] - segments[i-1]['end']
                if gap > 1.5:  # Pausa longa -> possível mudança
                    seg['speaker'] = 'Falante_B' if segments[i-1]['speaker'] == 'Falante_A' else 'Falante_A'
        
        return segments
    
    def _create_semantic_blocks(self, segments, video_dir, max_block_duration=900):
        """Agrupa segmentos por tópico semântico"""
        blocks = []
        current_block = []
        current_topic = ""
        block_num = 1
        
        for i, seg in enumerate(segments):
            text = seg['text'].lower()
            
            # Detecta mudança de tópico
            topic_keywords = {
                'introdução': ['olá', 'bem-vindo', 'hoje vou', 'neste vídeo'],
                'conclusão': ['resumindo', 'concluindo', 'finalizando', 'em suma'],
                'pergunta': ['?', 'pergunta', 'dúvida', 'como assim'],
                'exemplo': ['por exemplo', 'vamos supor', 'imagina que', 'caso']
            }
            
            new_topic = None
            for topic, keywords in topic_keywords.items():
                if any(keyword in text for keyword in keywords):
                    new_topic = topic
                    break
            
            # Se mudou de tópico ou bloco muito longo, fecha bloco atual
            if (new_topic and new_topic != current_topic and current_block) or \
               (seg['end'] - current_block[0]['start'] if current_block else 0) > max_block_duration:
                
                if current_block:
                    block_path = self._save_semantic_block(
                        current_block, video_dir, block_num, current_topic or "geral"
                    )
                    blocks.append(block_path)
                    block_num += 1
                
                current_block = [seg]
                current_topic = new_topic or ""
            else:
                current_block.append(seg)
                if new_topic and not current_topic:
                    current_topic = new_topic
        
        # Salva último bloco
        if current_block:
            block_path = self._save_semantic_block(
                current_block, video_dir, block_num, current_topic or "geral"
            )
            blocks.append(block_path)
        
        return blocks
    
    def _save_semantic_block(self, segments, video_dir, block_num, topic):
        """Salva bloco semântico com metadados"""
        block_path = video_dir / f"bloco_{block_num:02d}_{topic}.json"
        
        start = segments[0]['start']
        end = segments[-1]['end']
        duration = end - start
        
        # Extrai frases importantes
        all_text = ' '.join([s['text'].strip() for s in segments])
        sentences = re.split(r'[.!?]+', all_text)
        first_sentence = sentences[0][:100] if sentences else ""
        last_sentence = sentences[-1][:100] if len(sentences) > 1 else ""
        
        # Detecta falantes no bloco
        speakers = list(set(s.get('speaker', 'Desconhecido') for s in segments))
        
        data = {
            'bloco_numero': block_num,
            'topico': topic,
            'inicio': start,
            'fim': end,
            'duracao': duration,
            'frase_inicial': first_sentence,
            'frase_final': last_sentence,
            'falantes': speakers,
            'texto_completo': all_text,
            'segmentos': segments,
            'tags_semanticas': self._extract_semantic_tags(all_text)
        }
        
        with open(block_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        self.log(f"   📦 Bloco {block_num:02d} ({topic}): {start:.0f}s-{end:.0f}s ({duration:.0f}s)")
        self.log(f"      👥 Falantes: {', '.join(speakers)}")
        
        return block_path
    
    def _extract_semantic_tags(self, text):
        """Extrai tags semânticas do texto"""
        text_lower = text.lower()
        tags = []
        
        keyword_categories = {
            'aprendizado': ['aprender', 'ensinar', 'estudar', 'conhecimento'],
            'neurociencia': ['cérebro', 'mente', 'neurônio', 'memória'],
            'produtividade': ['produtivo', 'eficiente', 'tempo', 'foco'],
            'saude': ['saúde', 'bem-estar', 'exercício', 'alimentação'],
            'tecnologia': ['app', 'software', 'digital', 'internet'],
            'motivacao': ['motivação', 'inspiração', 'superar', 'desafio']
        }
        
        for category, keywords in keyword_categories.items():
            if any(keyword in text_lower for keyword in keywords):
                tags.append(category)
        
        return tags[:3]
    
    def analyze_blocks_intelligently(self, blocks, video_dir, mode='rules', short_mode='padrao'):
        """
        Curadoria inteligente com análise narrativa
        """
        self.log("\n" + "="*60)
        self.log(f"🤖 PASSO 3: CUADORIA INTELIGENTE ({mode.upper()})")
        self.log(f"📱 Modo Shorts: {short_mode.upper()}")
        self.log("="*60)
        
        all_cuts = {
            'cortes_medios': [],
            'shorts': [],
            'metadata': {
                'mode': mode,
                'short_mode': short_mode,
                'total_blocos': len(blocks)
            }
        }
        
        for i, block_path in enumerate(blocks, 1):
            self.log(f"\n🔍 [{i}/{len(blocks)}] Analisando {block_path.name}")
            
            with open(block_path, 'r', encoding='utf-8') as f:
                block_data = json.load(f)
            
            # Análise baseada no modo selecionado
            if mode == 'gemini':
                cuts = self._analyze_with_gemini_v2(block_data, video_dir, i, short_mode)
            elif mode == 'llama':
                cuts = self._analyze_with_llama(block_data, video_dir, i, short_mode)
            else:
                cuts = self._analyze_with_smart_rules(block_data, short_mode)
            
            # Adiciona informações do bloco
            for cut in cuts['cortes_medios']:
                cut['bloco_origem'] = block_path.name
                cut['topico_bloco'] = block_data.get('topico', 'geral')
            
            for cut in cuts['shorts']:
                cut['bloco_origem'] = block_path.name
                cut['topico_bloco'] = block_data.get('topico', 'geral')
                cut['modo_short'] = short_mode
            
            all_cuts['cortes_medios'].extend(cuts['cortes_medios'])
            all_cuts['shorts'].extend(cuts['shorts'])
            
            self.log(f"   ✅ {len(cuts['cortes_medios'])} cortes | {len(cuts['shorts'])} shorts")
        
        # Filtra e valida cortes
        all_cuts = self._validate_and_filter_cuts(all_cuts)
        
        # Salva resultados
        self._save_intelligent_report(all_cuts, video_dir)
        
        self.log(f"\n📊 TOTAL FINAL: {len(all_cuts['cortes_medios'])} cortes | {len(all_cuts['shorts'])} shorts")
        
        return all_cuts
    
    def _analyze_with_gemini_v2(self, block_data, video_dir, block_num, short_mode):
        """Análise com Gemini melhorada"""
        if not self.gemini_api_key:
            self.log("   ⚠️  Gemini não configurado, usando regras inteligentes...")
            return self._analyze_with_smart_rules(block_data, short_mode)
        
        try:
            # Usa modelo correto
            genai.configure(api_key=self.gemini_api_key)
            model = genai.GenerativeModel('gemini-1.5-flash')
            
            text = block_data['texto_completo'][:4000]
            
            prompt = f"""ANALISADOR DE CONTEÚDO PARA VÍDEOS

TEXTO DO BLOCO:
"{text}"

INFORMAÇÕES:
- Início do bloco: {block_data['inicio']:.0f} segundos
- Fim do bloco: {block_data['fim']:.0f} segundos
- Duração: {block_data['duracao']:.0f} segundos
- Tópico: {block_data.get('topico', 'Não identificado')}
- Falantes: {', '.join(block_data.get('falantes', ['Desconhecido']))}

SUA TAREFA:
1. Identifique CORTES MÉDIOS (2-10 minutos) que sejam narrativamente completos
2. Identifique SHORTS (15-90 segundos) impactantes

PARA CADA CORTE, forneça:
CORTE_MEDIO|[inicio_seconds]|[fim_seconds]|[tema]|[frase_inicial]|[frase_final]|[motivo_do_corte]

PARA CADA SHORT, forneça:
SHORT|[inicio_seconds]|[fim_seconds]|[tema]|[frase_chave]|[impacto]|[falante_principal]

REGRAS:
- Cortes médios devem ter começo, meio e fim claros
- Shorts devem ser autocontidos e impactantes
- Não crie cortes com menos de 120 segundos (exceto shorts)
- Não crie shorts com mais de 90 segundos
- Certifique-se que os timestamps estão dentro do bloco

EXEMPLO DE RESPOSTA:
CORTE_MEDIO|125.5|485.2|Hábitos produtivos|"Vamos falar sobre hábitos"|"É assim que você mantém consistência"|Explicação completa sobre criação de hábitos com exemplos práticos
SHORT|45.3|72.8|Segredo da felicidade|"A felicidade está nas pequenas coisas"|Momento de reflexão profunda|Apresentador

Responda APENAS com os cortes no formato acima, um por linha."""
            
            response = model.generate_content(prompt)
            ai_text = response.text
            
            # Debug
            debug_path = video_dir / f"gemini_analysis_{block_num:02d}.txt"
            with open(debug_path, 'w', encoding='utf-8') as f:
                f.write(f"PROMPT:\n{prompt}\n\nRESPOSTA:\n{ai_text}")
            
            # Processa resposta
            cuts = self._parse_gemini_response_v2(ai_text, block_data, short_mode)
            
            if not cuts['cortes_medios'] and not cuts['shorts']:
                self.log("   ⚠️  Gemini não encontrou cortes válidos, usando regras...")
                return self._analyze_with_smart_rules(block_data, short_mode)
            
            return cuts
            
        except Exception as e:
            self.log(f"   ❌ Erro Gemini: {e}")
            return self._analyze_with_smart_rules(block_data, short_mode)
    
    def _parse_gemini_response_v2(self, text, block_data, short_mode):
        """Parser inteligente para resposta do Gemini"""
        cuts = {'cortes_medios': [], 'shorts': []}
        
        block_start = block_data['inicio']
        block_end = block_data['fim']
        
        for line in text.strip().split('\n'):
            line = line.strip()
            
            if not line or '|' not in line:
                continue
            
            parts = line.split('|')
            if len(parts) < 6:
                continue
            
            try:
                tipo = parts[0].strip().upper()
                start_abs = float(parts[1])
                end_abs = float(parts[2])
                
                # Converte para tempo absoluto no vídeo
                start = block_start + start_abs
                end = block_start + end_abs
                
                # Valida se está dentro do bloco
                if start < block_start or end > block_end:
                    continue
                
                duration = end - start
                
                if tipo == 'CORTE_MEDIO':
                    # Validação para cortes médios
                    if 120 <= duration <= 600:  # 2-10 minutos
                        cut = {
                            'tipo': 'corte_medio',
                            'tema': parts[3].strip() if len(parts) > 3 else 'Sem tema',
                            'inicio': start,
                            'fim': end,
                            'duracao': duration,
                            'frase_inicial': parts[4].strip() if len(parts) > 4 else '',
                            'frase_final': parts[5].strip() if len(parts) > 5 else '',
                            'motivo': parts[6].strip() if len(parts) > 6 else 'Narrativa completa',
                            'coesao_score': self._calculate_cohesion_score(duration, parts[6] if len(parts) > 6 else ''),
                            'tags': block_data.get('tags_semanticas', []),
                            'falantes': block_data.get('falantes', ['Desconhecido'])
                        }
                        cuts['cortes_medios'].append(cut)
                
                elif tipo == 'SHORT':
                    # Validação para shorts
                    if 15 <= duration <= 90:  # 15-90 segundos
                        short = {
                            'tipo': 'short',
                            'modo': short_mode,
                            'tema': parts[3].strip() if len(parts) > 3 else 'Momento impactante',
                            'inicio': start,
                            'fim': end,
                            'duracao': duration,
                            'frase_chave': parts[4].strip() if len(parts) > 4 else '',
                            'impacto': parts[5].strip() if len(parts) > 5 else 'Alto impacto',
                            'falante_principal': parts[6].strip() if len(parts) > 6 else 'Desconhecido',
                            'viral_score': self._calculate_viral_score(parts[4] if len(parts) > 4 else ''),
                            'tags': block_data.get('tags_semanticas', [])
                        }
                        cuts['shorts'].append(short)
                        
            except (ValueError, IndexError) as e:
                continue
        
        return cuts
    
    def _analyze_with_llama(self, block_data, video_dir, block_num, short_mode):
        """Análise com Llama (requer Ollama)"""
        try:
            import ollama
            
            prompt = f"""Encontre cortes narrativos neste texto: {block_data['texto_completo'][:2000]}
            
            Forneça no formato:
            CORTE|inicio|fim|tema|frase_inicial|frase_final|motivo
            SHORT|inicio|fim|tema|frase_chave|impacto|falante"""
            
            response = ollama.chat(
                model='llama3',
                messages=[{'role': 'user', 'content': prompt}]
            )
            
            cuts = self._parse_gemini_response_v2(response['message']['content'], block_data, short_mode)
            
            if not cuts['cortes_medios'] and not cuts['shorts']:
                return self._analyze_with_smart_rules(block_data, short_mode)
            
            return cuts
        except Exception as e:
            self.log(f"   ❌ Erro Llama: {e}")
            return self._analyze_with_smart_rules(block_data, short_mode)
    
    def _analyze_with_smart_rules(self, block_data, short_mode):
        """Regras inteligentes baseadas em análise de texto"""
        cuts = {'cortes_medios': [], 'shorts': []}
        
        text = block_data['texto_completo'].lower()
        sentences = re.split(r'[.!?]+', block_data['texto_completo'])
        
        # Detecção de cortes médios por estrutura narrativa
        narrative_segments = []
        current_narrative = []
        
        for i, seg in enumerate(block_data['segmentos']):
            seg_text = seg['text'].lower()
            
            # Verifica se é início de nova narrativa
            narrative_starters = ['primeiro', 'vamos começar', 'neste vídeo', 'hoje vou', 'agora vamos']
            is_narrative_start = any(starter in seg_text for starter in narrative_starters)
            
            if is_narrative_start and current_narrative:
                # Fecha narrativa anterior se tiver mais de 2 minutos
                if len(current_narrative) >= 3:
                    narrative_segments.append(current_narrative)
                current_narrative = [seg]
            else:
                current_narrative.append(seg)
        
        # Adiciona última narrativa
        if len(current_narrative) >= 3:
            narrative_segments.append(current_narrative)
        
        # Cria cortes médios das narrativas
        for i, narrative in enumerate(narrative_segments, 1):
            start = narrative[0]['start']
            end = narrative[-1]['end']
            duration = end - start
            
            if 180 <= duration <= 600:  # 3-10 minutos
                # Extrai tema
                all_text = ' '.join([s['text'] for s in narrative])
                theme = self._extract_main_theme(all_text)
                
                cuts['cortes_medios'].append({
                    'tipo': 'corte_medio',
                    'tema': theme,
                    'inicio': start,
                    'fim': end,
                    'duracao': duration,
                    'frase_inicial': narrative[0]['text'][:100],
                    'frase_final': narrative[-1]['text'][:100],
                    'motivo': f'Narrativa completa sobre {theme} com {len(narrative)} segmentos',
                    'coesao_score': min(10, len(narrative) / 10 * 10),
                    'tags': block_data.get('tags_semanticas', []),
                    'falantes': list(set(s.get('speaker', 'Desconhecido') for s in narrative))
                })
        
        # Detecção de shorts por impacto
        viral_patterns = [
            (r'\b(incrível|incrivel|surpreendente|fantástico)\b', 9),
            (r'\b(segredo|mistério|revelação|descoberta)\b', 8),
            (r'\b(nunca|jamais|sempre|eternamente)\b', 7),
            (r'\b(importante|essencial|crucial|vital)\b', 7),
            (r'\?(?:\s+[A-Z])', 6),
        ]
        
        for i, seg in enumerate(block_data['segmentos']):
            seg_text = seg['text'].lower()
            viral_score = 0
            
            for pattern, score in viral_patterns:
                if re.search(pattern, seg_text, re.IGNORECASE):
                    viral_score = max(viral_score, score)
            
            # Se tem score viral suficiente, cria short
            if viral_score >= 7 and i + 2 < len(block_data['segmentos']):
                start = seg['start']
                end = block_data['segmentos'][i + 2]['end']
                duration = end - start
                
                if 15 <= duration <= 60:
                    frase_chave = seg['text'][:80]
                    
                    cuts['shorts'].append({
                        'tipo': 'short',
                        'modo': short_mode,
                        'tema': self._extract_main_theme(seg['text']),
                        'inicio': start,
                        'fim': end,
                        'duracao': duration,
                        'frase_chave': frase_chave,
                        'impacto': f'Momento viral (score: {viral_score}/10)',
                        'falante_principal': seg.get('speaker', 'Desconhecido'),
                        'viral_score': viral_score,
                        'tags': block_data.get('tags_semanticas', [])
                    })
        
        return cuts
    
    def _extract_main_theme(self, text):
        """Extrai tema principal do texto"""
        text_lower = text.lower()
        
        theme_keywords = {
            'produtividade': ['produtividade', 'eficiencia', 'tempo', 'foco'],
            'aprendizado': ['aprender', 'estudar', 'conhecimento', 'sabedoria'],
            'saude': ['saúde', 'bem-estar', 'exercicio', 'alimentação'],
            'mente': ['mente', 'cérebro', 'pensamento', 'mental'],
            'relacionamentos': ['amigo', 'família', 'relacionamento', 'amor'],
            'finanças': ['dinheiro', 'investimento', 'economia', 'finanças'],
            'tecnologia': ['tecnologia', 'app', 'software', 'digital']
        }
        
        scores = {theme: 0 for theme in theme_keywords}
        
        for theme, keywords in theme_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    scores[theme] += text_lower.count(keyword)
        
        if max(scores.values()) > 0:
            return max(scores.items(), key=lambda x: x[1])[0]
        
        return "Informação útil"
    
    def _calculate_cohesion_score(self, duration, motivo_text):
        """Calcula score de coesão narrativa"""
        score = 5
        
        if 'completo' in motivo_text.lower():
            score += 2
        if 'narrativa' in motivo_text.lower():
            score += 2
        if 'exemplo' in motivo_text.lower():
            score += 1
        
        if 180 <= duration <= 420:
            score += 2
        elif duration > 600:
            score -= 1
        
        return min(10, max(1, score))
    
    def _calculate_viral_score(self, frase):
        """Calcula score viral baseado na frase"""
        score = 5
        
        viral_indicators = [
            ('?', 1),
            ('!', 2),
            ('segredo', 3),
            ('incrível', 2),
            ('nunca', 2),
            ('importante', 1),
            ('você sabia', 2),
            ('atenção', 2)
        ]
        
        frase_lower = frase.lower()
        for indicator, points in viral_indicators:
            if indicator in frase_lower:
                score += points
        
        return min(10, max(1, score))
    
    def _validate_and_filter_cuts(self, all_cuts):
        """Valida e filtra cortes para garantir qualidade"""
        validated = {'cortes_medios': [], 'shorts': []}
        
        # Filtra cortes médios
        for cut in all_cuts['cortes_medios']:
            if not (120 <= cut['duracao'] <= 600):
                continue
            
            if cut.get('coesao_score', 0) < 4:
                continue
            
            is_duplicate = False
            for existing in validated['cortes_medios']:
                if abs(existing['inicio'] - cut['inicio']) < 30:
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                validated['cortes_medios'].append(cut)
        
        # Filtra shorts
        for short in all_cuts['shorts']:
            if not (15 <= short['duracao'] <= 90):
                continue
            
            if short.get('viral_score', 0) < 5:
                continue
            
            is_duplicate = False
            for existing in validated['shorts']:
                if abs(existing['inicio'] - short['inicio']) < 10:
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                validated['shorts'].append(short)
        
        validated['metadata'] = all_cuts['metadata']
        validated['metadata']['cortes_validados'] = len(validated['cortes_medios'])
        validated['metadata']['shorts_validados'] = len(validated['shorts'])
        
        return validated
    
    def _save_intelligent_report(self, cuts, video_dir):
        """Salva relatório inteligente e legível"""
        # JSON técnico
        with open(video_dir / "cortes_detalhados.json", 'w', encoding='utf-8') as f:
            json.dump(cuts, f, ensure_ascii=False, indent=2)
        
        # Relatório legível
        report_path = video_dir / "RELATORIO_COMPLETO.txt"
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write("="*70 + "\n")
            f.write("RELATÓRIO DE CORTES INTELIGENTES - v0.5\n")
            f.write("="*70 + "\n\n")
            
            # Metadados
            f.write("📊 METADADOS DO PROCESSAMENTO\n")
            f.write("-"*50 + "\n")
            f.write(f"Modo de análise: {cuts['metadata'].get('mode', 'N/A').upper()}\n")
            f.write(f"Modo shorts: {cuts['metadata'].get('short_mode', 'N/A').upper()}\n")
            f.write(f"Total de blocos: {cuts['metadata'].get('total_blocos', 0)}\n")
            f.write(f"Cortes validados: {cuts['metadata'].get('cortes_validados', 0)}\n")
            f.write(f"Shorts validados: {cuts['metadata'].get('shorts_validados', 0)}\n")
            f.write(f"Data: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            # Cortes médios
            if cuts['cortes_medios']:
                f.write("\n🎬 CORTES MÉDIOS (2-10 minutos)\n")
                f.write("="*50 + "\n\n")
                
                for i, cut in enumerate(cuts['cortes_medios'], 1):
                    f.write(f"{i}. {cut['tema'].upper()}\n")
                    f.write(f"   ⏱️  {cut['inicio']:.0f}s - {cut['fim']:.0f}s ({cut['duracao']:.0f}s)\n")
                    f.write(f"   📍 Bloco: {cut.get('bloco_origem', 'N/A')}\n")
                    f.write(f"   🎯 Coesão: {cut.get('coesao_score', 'N/A')}/10\n")
                    f.write(f"   🗣️  Falantes: {', '.join(cut.get('falantes', ['N/A']))}\n")
                    f.write(f"   🏷️  Tags: {', '.join(cut.get('tags', ['N/A']))}\n")
                    f.write(f"   📖 Início: \"{cut.get('frase_inicial', '')[:80]}...\"\n")
                    f.write(f"   📖 Fim: \"{cut.get('frase_final', '')[:80]}...\"\n")
                    f.write(f"   💡 Motivo: {cut.get('motivo', 'N/A')}\n")
                    f.write("-"*40 + "\n\n")
            
            # Shorts
            if cuts['shorts']:
                f.write("\n📱 SHORTS (15-90 segundos)\n")
                f.write("="*50 + "\n\n")
                
                for i, short in enumerate(cuts['shorts'], 1):
                    f.write(f"{i}. {short['tema'].upper()} ({short.get('modo', 'N/A').upper()})\n")
                    f.write(f"   ⏱️  {short['inicio']:.0f}s - {short['fim']:.0f}s ({short['duracao']:.0f}s)\n")
                    f.write(f"   📍 Bloco: {short.get('bloco_origem', 'N/A')}\n")
                    f.write(f"   ⭐ Viralidade: {short.get('viral_score', 'N/A')}/10\n")
                    f.write(f"   🎯 Impacto: {short.get('impacto', 'N/A')}\n")
                    f.write(f"   🗣️  Falante: {short.get('falante_principal', 'N/A')}\n")
                    f.write(f"   🏷️  Tags: {', '.join(short.get('tags', ['N/A']))}\n")
                    f.write(f"   💎 Frase-chave: \"{short.get('frase_chave', '')[:100]}...\"\n")
                    f.write("-"*40 + "\n\n")
            
            # Resumo
            f.write("\n📈 RESUMO ESTATÍSTICO\n")
            f.write("="*50 + "\n")
            
            if cuts['cortes_medios']:
                avg_duration = sum(c['duracao'] for c in cuts['cortes_medios']) / len(cuts['cortes_medios'])
                avg_cohesion = sum(c.get('coesao_score', 5) for c in cuts['cortes_medios']) / len(cuts['cortes_medios'])
                
                f.write(f"Média duração cortes: {avg_duration:.1f}s ({avg_duration/60:.1f}min)\n")
                f.write(f"Média coesão: {avg_cohesion:.1f}/10\n")
            
            if cuts['shorts']:
                avg_short_duration = sum(s['duracao'] for s in cuts['shorts']) / len(cuts['shorts'])
                avg_viral = sum(s.get('viral_score', 5) for s in cuts['shorts']) / len(cuts['shorts'])
                
                f.write(f"Média duração shorts: {avg_short_duration:.1f}s\n")
                f.write(f"Média viralidade: {avg_viral:.1f}/10\n")
            
            f.write("\n" + "="*70 + "\n")
            f.write("✅ RELATÓRIO GERADO COM SUCESSO\n")
            f.write("="*70 + "\n")
        
        self.log(f"\n📄 Relatório salvo em: {report_path}")
    
    def cut_videos_advanced(self, video_path, cuts, video_dir, apply_edits=True, 
                           short_mode='padrao', progress_cb=None):
        """
        PASSO 4: Cortes avançados com diferentes modos
        """
        self.log("\n" + "="*60)
        self.log(f"✂️  PASSO 4: CORTES AVANÇADOS")
        self.log(f"   🎬 Edições: {'SIM' if apply_edits else 'NÃO'}")
        self.log(f"   📱 Modo shorts: {short_mode.upper()}")
        self.log("="*60)
        
        cortes_dir = video_dir / "cortes_medios"
        shorts_dir = video_dir / "shorts"
        cortes_dir.mkdir(exist_ok=True)
        shorts_dir.mkdir(exist_ok=True)
        
        total = len(cuts['cortes_medios']) + len(cuts['shorts'])
        current = 0
        
        # Cortes médios
        for i, cut in enumerate(cuts['cortes_medios'], 1):
            self.log(f"\n[{current+1}/{total}] 🎬 CORTE: {cut['tema']}")
            self.log(f"   ⏱️  {cut['inicio']:.0f}s-{cut['fim']:.0f}s ({cut['duracao']:.0f}s)")
            
            safe_theme = re.sub(r'[^\w\s-]', '', cut['tema'].lower())
            safe_theme = re.sub(r'\s+', '_', safe_theme)[:30]
            
            filename = f"corte_{i:02d}_{safe_theme}.mp4"
            out_path = cortes_dir / filename
            
            try:
                self._cut_advanced(
                    video_path, 
                    cut['inicio'], 
                    cut['fim'], 
                    out_path, 
                    apply_edits=apply_edits,
                    is_short=False
                )
                
                self._save_cut_metadata(cut, out_path)
                self.log(f"   ✅ Salvo: {filename}")
                
            except Exception as e:
                self.log(f"   ❌ Erro: {e}")
            
            current += 1
            if progress_cb:
                progress_cb(current / total * 100)
        
        # Shorts
        for i, short in enumerate(cuts['shorts'], 1):
            self.log(f"\n[{current+1}/{total}] 📱 SHORT: {short['tema']}")
            self.log(f"   ⏱️  {short['inicio']:.0f}s-{short['fim']:.0f}s ({short['duracao']:.0f}s)")
            self.log(f"   🎯 Modo: {short_mode}")
            
            safe_theme = re.sub(r'[^\w\s-]', '', short['tema'].lower())
            safe_theme = re.sub(r'\s+', '_', safe_theme)[:30]
            
            filename = f"short_{i:02d}_{safe_theme}.mp4"
            out_path = shorts_dir / filename
            
            try:
                if short_mode == 'pronto':
                    self._create_ready_short(
                        video_path,
                        short['inicio'],
                        short['fim'],
                        out_path,
                        short.get('falante_principal', 'Desconhecido'),
                        apply_edits=apply_edits
                    )
                else:
                    self._cut_advanced(
                        video_path,
                        short['inicio'],
                        short['fim'],
                        out_path,
                        apply_edits=apply_edits,
                        is_short=True
                    )
                
                self._save_cut_metadata(short, out_path)
                self.log(f"   ✅ Salvo: {filename}")
                
            except Exception as e:
                self.log(f"   ❌ Erro: {e}")
            
            current += 1
            if progress_cb:
                progress_cb(current / total * 100)
        
        self.end_process_timer()
        self.log("\n✅ Todos os vídeos processados com sucesso!")
    
    def _cut_advanced(self, video, start, end, output, apply_edits=True, is_short=False, margin=1.0):
        """Corte avançado com opções de edição"""
        s = max(0, start - margin)
        e = end + margin
        
        if apply_edits:
            if is_short:
                speed = 1.1
            else:
                speed = 1.3
            
            filter_complex = f"[0:v]hflip,setpts=PTS/{speed}[v];[0:a]atempo={speed},volume=-4dB[a]"
            
            cmd = [
                'ffmpeg', '-ss', str(s), '-i', str(video),
                '-to', str(e - s),
                '-filter_complex', filter_complex,
                '-map', '[v]', '-map', '[a]',
                '-c:v', 'libx264', '-preset', 'medium', '-crf', '23',
                '-c:a', 'aac', '-b:a', '128k',
                str(output), '-y', '-loglevel', 'error'
            ]
        else:
            cmd = [
                'ffmpeg', '-ss', str(s), '-i', str(video),
                '-to', str(e - s), '-c', 'copy',
                str(output), '-y', '-loglevel', 'error'
            ]
        
        subprocess.run(cmd, check=True, capture_output=True)
    
    def _create_ready_short(self, video, start, end, output, main_speaker, apply_edits=True, margin=1.0):
        """Cria short pronto (vertical 9:16)"""
        s = max(0, start - margin)
        e = end + margin
        duration = e - s
        
        speed = 1.2 if apply_edits else 1.0
        
        # Filtro para vertical 9:16
        filter_complex = f"[0:v]crop=ih*9/16:ih,scale=1080:1920,setsar=1[v];[0:a]atempo={speed},volume=-4dB[a]"
        
        cmd = [
            'ffmpeg', '-ss', str(s), '-i', str(video),
            '-to', str(duration),
            '-filter_complex', filter_complex,
            '-map', '[v]', '-map', '[a]',
            '-c:v', 'libx264', '-preset', 'fast', '-crf', '22',
            '-c:a', 'aac', '-b:a', '128k',
            str(output), '-y', '-loglevel', 'error'
        ]
        
        subprocess.run(cmd, check=True, capture_output=True)
    
    def _save_cut_metadata(self, cut_data, video_path):
        """Salva metadados do corte junto com o vídeo"""
        meta_path = Path(str(video_path).replace('.mp4', '_INFO.txt'))
        
        with open(meta_path, 'w', encoding='utf-8') as f:
            f.write("="*60 + "\n")
            f.write("INFORMAÇÕES DO CORTE\n")
            f.write("="*60 + "\n\n")
            
            f.write(f"TÍTULO: {cut_data.get('tema', 'Sem título').upper()}\n")
            f.write(f"TIPO: {cut_data.get('tipo', 'desconhecido').upper()}\n")
            
            if cut_data.get('tipo') == 'short':
                f.write(f"MODO: {cut_data.get('modo', 'padrao').upper()}\n")
                f.write(f"IMPACTO: {cut_data.get('impacto', 'N/A')}\n")
                f.write(f"SCORE VIRAL: {cut_data.get('viral_score', 'N/A')}/10\n")
            
            f.write(f"\n⏱️  TIMESTAMPS:\n")
            f.write(f"   Início: {cut_data.get('inicio', 0):.1f}s\n")
            f.write(f"   Fim: {cut_data.get('fim', 0):.1f}s\n")
            f.write(f"   Duração: {cut_data.get('duracao', 0):.1f}s\n")
            
            f.write(f"\n📝 CONTEÚDO:\n")
            if 'frase_inicial' in cut_data:
                f.write(f"   Frase inicial: \"{cut_data['frase_inicial'][:150]}...\"\n")
            if 'frase_final' in cut_data:
                f.write(f"   Frase final: \"{cut_data['frase_final'][:150]}...\"\n")
            elif 'frase_chave' in cut_data:
                f.write(f"   Frase-chave: \"{cut_data['frase_chave'][:150]}...\"\n")
            
            f.write(f"\n🎯 ANÁLISE:\n")
            f.write(f"   Motivo do corte: {cut_data.get('motivo', 'N/A')}\n")
            
            if 'coesao_score' in cut_data:
                f.write(f"   Score de coesão: {cut_data['coesao_score']}/10\n")
            
            f.write(f"\n👥 FALANTES:\n")
            if 'falantes' in cut_data:
                f.write(f"   {', '.join(cut_data['falantes'])}\n")
            elif 'falante_principal' in cut_data:
                f.write(f"   {cut_data['falante_principal']}\n")
            
            f.write(f"\n🏷️  TAGS: {', '.join(cut_data.get('tags', ['N/A']))}\n")
            
            f.write(f"\n📁 ORIGEM: {cut_data.get('bloco_origem', 'N/A')}\n")
            f.write(f"📅 GERADO EM: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            
            f.write("\n" + "="*60 + "\n")
