"""
Interface Gráfica v0.5
Usa video_processor_v2.py como backend

COMO USAR:
python video_gui.py
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import time
import os
import subprocess
import webbrowser
from video_processor_v2 import VideoProcessorV2


class VideoAutomationGUI:
    """Interface Gráfica Completa v0.5"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🎬 Automação de Vídeos v0.5 - Curadoria Inteligente")
        self.root.geometry("800x800")
        self.root.resizable(False, False)
        
        self.processor = VideoProcessorV2(callback=self.log_message)
        self.processing = False
        self.result_dir = None
        
        self.setup_ui()
        
    def setup_ui(self):
        """Cria interface"""
        
        # Frame principal com scroll
        main_canvas = tk.Canvas(self.root)
        scrollbar = ttk.Scrollbar(self.root, orient="vertical", command=main_canvas.yview)
        main = ttk.Frame(main_canvas, padding="20")
        
        main_canvas.create_window((0, 0), window=main, anchor="nw")
        main_canvas.configure(yscrollcommand=scrollbar.set)
        
        main_canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Título
        title = ttk.Label(main, text="🎬 AUTOMAÇÃO DE VÍDEOS v0.5", 
                         font=('Arial', 18, 'bold'))
        title.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # URL
        ttk.Label(main, text="URL do YouTube:", font=('Arial', 10, 'bold')).grid(
            row=1, column=0, sticky=tk.W, pady=5)
        self.url_entry = ttk.Entry(main, width=70, font=('Arial', 10))
        self.url_entry.grid(row=1, column=1, columnspan=2, pady=5, padx=5, sticky=tk.W+tk.E)
        
        # Seleção de tempo
        time_frame = ttk.LabelFrame(main, text="⏱️  Processar apenas parte do vídeo", padding="10")
        time_frame.grid(row=2, column=0, columnspan=3, pady=10, sticky=tk.W+tk.E)
        
        self.process_full_var = tk.BooleanVar(value=True)
        ttk.Radiobutton(time_frame, text="Vídeo completo", 
                       variable=self.process_full_var, value=True,
                       command=self.toggle_time_selection).grid(row=0, column=0, sticky=tk.W, padx=5)
        
        ttk.Radiobutton(time_frame, text="Apenas primeiros:", 
                       variable=self.process_full_var, value=False,
                       command=self.toggle_time_selection).grid(row=0, column=1, sticky=tk.W, padx=5)
        
        self.time_limit_var = tk.IntVar(value=30)
        self.time_spinbox = ttk.Spinbox(time_frame, from_=5, to=180, increment=5, 
                                        textvariable=self.time_limit_var, width=10,
                                        state='disabled')
        self.time_spinbox.grid(row=0, column=2, padx=5)
        
        ttk.Label(time_frame, text="minutos").grid(row=0, column=3, sticky=tk.W)
        
        # Gemini API Key
        ttk.Label(main, text="Gemini API Key:", font=('Arial', 10, 'bold')).grid(
            row=3, column=0, sticky=tk.W, pady=5)
        
        api_frame = ttk.Frame(main)
        api_frame.grid(row=3, column=1, columnspan=2, pady=5, sticky=tk.W+tk.E)
        
        self.api_entry = ttk.Entry(api_frame, width=50, show="*", font=('Arial', 10))
        self.api_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        link = ttk.Label(api_frame, text="Obter grátis →", foreground="blue", 
                        cursor="hand2", font=('Arial', 9, 'underline'))
        link.pack(side=tk.LEFT, padx=10)
        link.bind("<Button-1>", lambda e: self.open_url("https://aistudio.google.com/app/apikey"))
        
        # Opções
        options_frame = ttk.LabelFrame(main, text="⚙️  Opções de Processamento", padding="10")
        options_frame.grid(row=4, column=0, columnspan=3, pady=15, sticky=tk.W+tk.E)
        
        self.apply_edits_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(options_frame, text="Aplicar edições nos vídeos (velocidade 1.3x, volume -4dB, espelhar)", 
                       variable=self.apply_edits_var).grid(row=0, column=0, sticky=tk.W, pady=3)
        
        self.shutdown_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(options_frame, text="Desligar PC automaticamente após processar (aguarda 10 minutos)", 
                       variable=self.shutdown_var).grid(row=1, column=0, sticky=tk.W, pady=3)
        
        # Modo Shorts (NOVO)
        short_mode_frame = ttk.LabelFrame(options_frame, text="📱 Modo Shorts", padding="10")
        short_mode_frame.grid(row=2, column=0, sticky=tk.W, pady=10, columnspan=2)
        
        self.short_mode_var = tk.StringVar(value="padrao")
        
        ttk.Radiobutton(short_mode_frame, text="📱 Padrão (Horizontal, para edição manual)", 
                       variable=self.short_mode_var, value="padrao").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(short_mode_frame, text="🎬 Pronto (Vertical 9:16, já editado)", 
                       variable=self.short_mode_var, value="pronto").pack(side=tk.LEFT, padx=5)
        
        # Modo IA
        mode_frame = ttk.Frame(options_frame)
        mode_frame.grid(row=3, column=0, sticky=tk.W, pady=10, columnspan=2)
        
        ttk.Label(mode_frame, text="Modo de análise:", font=('Arial', 10, 'bold')).pack(
            side=tk.LEFT, padx=(0, 15))
        
        self.mode_var = tk.StringVar(value="rules")
        
        ttk.Radiobutton(mode_frame, text="⚡ Regras (Rápido e confiável)", 
                       variable=self.mode_var, value="rules").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(mode_frame, text="🤖 Gemini (Melhor qualidade)", 
                       variable=self.mode_var, value="gemini").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(mode_frame, text="🦙 Llama3 (Local)", 
                       variable=self.mode_var, value="llama").pack(side=tk.LEFT, padx=5)
        
        # Barra de progresso
        progress_frame = ttk.LabelFrame(main, text="📊 Progresso", padding="10")
        progress_frame.grid(row=5, column=0, columnspan=3, pady=10, sticky=tk.W+tk.E)
        
        self.progress_label = ttk.Label(progress_frame, text="Aguardando...", font=('Arial', 10))
        self.progress_label.pack(anchor=tk.W, pady=(0, 5))
        
        self.progress_bar = ttk.Progressbar(progress_frame, mode='indeterminate', length=700)
        self.progress_bar.pack(fill=tk.X, pady=5)
        
        # Logs
        log_frame = ttk.LabelFrame(main, text="📄 Logs do Processamento", padding="10")
        log_frame.grid(row=6, column=0, columnspan=3, pady=10, sticky=tk.W+tk.E)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=12, width=85, 
                                                  font=('Consolas', 9), wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # Botões
        btn_frame = ttk.Frame(main)
        btn_frame.grid(row=7, column=0, columnspan=3, pady=15)
        
        self.process_btn = ttk.Button(btn_frame, text="🚀 PROCESSAR VÍDEO", 
                                     command=self.start_processing, 
                                     style='Accent.TButton')
        self.process_btn.pack(side=tk.LEFT, padx=10, ipadx=20, ipady=10)
        
        self.cancel_btn = ttk.Button(btn_frame, text="❌ CANCELAR", 
                                     command=self.cancel_processing, 
                                     state='disabled')
        self.cancel_btn.pack(side=tk.LEFT, padx=10, ipadx=20, ipady=10)
        
        ttk.Button(btn_frame, text="📂 Abrir Pasta", 
                  command=self.open_folder).pack(side=tk.LEFT, padx=10, ipadx=15, ipady=10)
        
        # Estilo do botão principal
        style = ttk.Style()
        style.configure('Accent.TButton', font=('Arial', 11, 'bold'))
        
        # Atualiza scroll region
        main.update_idletasks()
        main_canvas.configure(scrollregion=main_canvas.bbox("all"))
    
    def toggle_time_selection(self):
        """Ativa/desativa seleção de tempo"""
        if self.process_full_var.get():
            self.time_spinbox.config(state='disabled')
        else:
            self.time_spinbox.config(state='normal')
    
    def log_message(self, msg):
        """Adiciona mensagem aos logs"""
        self.log_text.insert(tk.END, msg + "\n")
        self.log_text.see(tk.END)
        self.root.update()
    
    def update_progress(self, text, percent=None):
        """Atualiza barra de progresso"""
        self.progress_label.config(text=text)
        if percent is not None:
            self.progress_bar['mode'] = 'determinate'
            self.progress_bar['value'] = percent
        else:
            if self.progress_bar['mode'] != 'indeterminate':
                self.progress_bar['mode'] = 'indeterminate'
                self.progress_bar.start()
        self.root.update()
    
    def start_processing(self):
        """Inicia processamento em thread separada"""
        url = self.url_entry.get().strip()
        
        if not url:
            messagebox.showwarning("Atenção", "Cole a URL do vídeo do YouTube!")
            return
        
        if self.processing:
            messagebox.showinfo("Info", "Já está processando um vídeo!")
            return
        
        # Configura Gemini se necessário
        if self.mode_var.get() == 'gemini':
            api_key = self.api_entry.get().strip()
            if not api_key:
                resp = messagebox.askyesno(
                    "API Key não configurada",
                    "Gemini precisa de API Key (gratuita).\n\n"
                    "Deseja usar modo 'Regras' ao invés?"
                )
                if resp:
                    self.mode_var.set('rules')
                else:
                    return
            else:
                self.processor.set_gemini_key(api_key)
        
        self.processing = True
        self.process_btn.config(state='disabled')
        self.cancel_btn.config(state='normal')
        self.log_text.delete(1.0, tk.END)
        self.progress_bar.start()
        
        # Pega configurações
        time_limit = None if self.process_full_var.get() else self.time_limit_var.get()
        mode = self.mode_var.get()
        short_mode = self.short_mode_var.get()
        apply_edits = self.apply_edits_var.get()
        
        # Roda em thread separada
        thread = threading.Thread(
            target=self.process_video, 
            args=(url, time_limit, mode, short_mode, apply_edits), 
            daemon=True
        )
        thread.start()
    
    def process_video(self, url, time_limit_minutes=None, mode='rules', short_mode='padrao', apply_edits=True):
        """Thread de processamento com curadoria inteligente"""
        try:
            if time_limit_minutes:
                self.log_message(f"\n⏱️  Processando apenas primeiros {time_limit_minutes} minutos\n")
            
            self.update_progress("📥 Baixando vídeo...")
            
            # PASSO 1: Download
            result = self.processor.download_video(url)
            self.result_dir = result['video_dir']
            
            self.update_progress("🎤 Transcrevendo com análise semântica...")
            
            # PASSO 2: Transcrição avançada
            blocks = self.processor.transcribe_with_speaker_detection(
                result['original'], 
                result['video_dir']
            )
            
            # Filtra blocos por tempo se necessário
            if time_limit_minutes:
                time_limit_seconds = time_limit_minutes * 60
                blocks = [
                    b for b in blocks 
                    if self._get_block_start_time(b) < time_limit_seconds
                ]
                self.log_message(f"\n⏱️  Usando {len(blocks)} blocos (até {time_limit_minutes}min)\n")
            
            mode_names = {'rules': 'REGRAS INTELIGENTES', 'gemini': 'GEMINI 1.5', 'llama': 'LLAMA3'}
            short_mode_names = {'padrao': 'PADRÃO', 'pronto': 'PRONTO (9:16)'}
            
            self.update_progress(f"🤖 Analisando com {mode_names.get(mode, mode)}...")
            self.log_message(f"\n📱 Modo Shorts: {short_mode_names.get(short_mode, short_mode)}")
            
            # PASSO 3: Análise inteligente
            cuts = self.processor.analyze_blocks_intelligently(
                blocks, 
                result['video_dir'], 
                mode=mode, 
                short_mode=short_mode
            )
            
            # Filtra cortes por tempo se necessário
            if time_limit_minutes:
                time_limit_seconds = time_limit_minutes * 60
                cuts['cortes_medios'] = [
                    c for c in cuts['cortes_medios'] 
                    if c['inicio'] < time_limit_seconds
                ]
                cuts['shorts'] = [
                    c for c in cuts['shorts'] 
                    if c['inicio'] < time_limit_seconds
                ]
            
            total_videos = len(cuts['cortes_medios']) + len(cuts['shorts'])
            
            if total_videos == 0:
                self.log_message("\n⚠️  Nenhum corte identificado!")
                messagebox.showwarning(
                    "Sem cortes",
                    "Não foi possível identificar cortes neste vídeo.\n\n"
                    "Tente:\n"
                    "- Outro vídeo\n"
                    "- Modo Gemini (melhor qualidade)\n"
                    "- Processar vídeo completo\n"
                    "- Verificar se o áudio está claro"
                )
                return
            
            self.update_progress(f"✂️  Cortando {total_videos} vídeos ({len(cuts['cortes_medios'])} cortes + {len(cuts['shorts'])} shorts)...", 0)
            
            # PASSO 4: Cortes avançados
            self.processor.cut_videos_advanced(
                result['original'],
                cuts,
                result['video_dir'],
                apply_edits=apply_edits,
                short_mode=short_mode,
                progress_cb=lambda p: self.update_progress(
                    f"✂️  Cortando vídeos... {int(p)}%", p
                )
            )
            
            self.update_progress("✅ Processamento concluído!", 100)
            
            # Mostra resumo
            self.log_message("\n" + "="*70)
            self.log_message("🎉 PROCESSAMENTO CONCLUÍDO COM SUCESSO!")
            self.log_message("="*70)
            
            # Pega informações da pasta
            folder_info = ""
            if hasattr(self.result_dir, 'name'):
                folder_info = self.result_dir.name
            elif isinstance(self.result_dir, str):
                folder_info = os.path.basename(self.result_dir)
            else:
                folder_info = str(self.result_dir)
            
            self.log_message(f"\n📁 Pasta: {folder_info}")
            self.log_message(f"🎬 Cortes médios: {len(cuts['cortes_medios'])}")
            self.log_message(f"📱 Shorts: {len(cuts['shorts'])} ({short_mode_names.get(short_mode, short_mode)})")
            
            # Mostra exemplos dos cortes
            if cuts['cortes_medios']:
                self.log_message(f"\n📝 Exemplo de corte:")
                first_cut = cuts['cortes_medios'][0]
                self.log_message(f"   Tema: {first_cut.get('tema', 'Sem tema')}")
                self.log_message(f"   Duração: {first_cut.get('duracao', 0):.1f}s")
                self.log_message(f"   Coesão: {first_cut.get('coesao_score', 'N/A')}/10")
            
            if cuts['shorts']:
                self.log_message(f"\n📱 Exemplo de short:")
                first_short = cuts['shorts'][0]
                self.log_message(f"   Tema: {first_short.get('tema', 'Sem tema')}")
                self.log_message(f"   Duração: {first_short.get('duracao', 0):.1f}s")
                self.log_message(f"   Viralidade: {first_short.get('viral_score', 'N/A')}/10")
            
            # Desligar PC?
            if self.shutdown_var.get():
                self.log_message("\n⏱️  PC será desligado em 10 minutos...")
                self.log_message("💾 Salve tudo e feche suas aplicações!\n")
                
                for i in range(10, 0, -1):
                    if not self.processing:  # Cancelado
                        return
                    self.log_message(f"⏰ Desligando em {i} minuto(s)...")
                    time.sleep(60)
                
                self.shutdown_pc()
            else:
                # Mostra mensagem de sucesso
                messagebox.showinfo(
                    "✅ Sucesso!", 
                    f"Vídeo processado com inteligência!\n\n"
                    f"📁 Pasta: {folder_info}\n"
                    f"🎬 {len(cuts['cortes_medios'])} cortes narrativos\n"
                    f"📱 {len(cuts['shorts'])} shorts ({short_mode_names.get(short_mode, short_mode)})\n"
                    f"🤖 Modo: {mode_names.get(mode, mode)}\n\n"
                    f"Clique em 'Abrir Pasta' para ver:\n"
                    f"- Vídeos cortados\n"
                    f"- RELATORIO_COMPLETO.txt\n"
                    f"- Arquivos INFO com detalhes"
                )
            
        except Exception as e:
            self.log_message(f"\n❌ ERRO CRÍTICO: {e}")
            import traceback
            self.log_message("\n" + traceback.format_exc())
            messagebox.showerror("Erro", f"Erro ao processar vídeo:\n\n{str(e)[:200]}")
        
        finally:
            self.processing = False
            self.process_btn.config(state='normal')
            self.cancel_btn.config(state='disabled')
            self.progress_bar.stop()
            self.update_progress("Aguardando próximo vídeo...", 0)
    
    def _get_block_start_time(self, block_path):
        """Pega tempo inicial do bloco"""
        try:
            import json
            with open(block_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('inicio', 0)
        except:
            return 0
    
    def cancel_processing(self):
        """Cancela processamento"""
        if messagebox.askyesno("Cancelar", "Tem certeza que deseja cancelar o processamento?"):
            self.processing = False
            self.log_message("\n⚠️  CANCELADO PELO USUÁRIO\n")
    
    def open_folder(self):
        """Abre pasta de saída"""
        folder = self.result_dir if self.result_dir else "./videos_processados"
        
        if os.path.exists(folder):
            if os.name == 'nt':  # Windows
                os.startfile(folder)
            else:  # Linux/Mac
                subprocess.run(['xdg-open', folder])
        else:
            messagebox.showinfo(
                "Pasta não existe", 
                "A pasta ainda não foi criada.\n\n"
                "Processe um vídeo primeiro!"
            )
    
    def open_url(self, url):
        """Abre URL no navegador"""
        webbrowser.open(url)
    
    def shutdown_pc(self):
        """Desliga PC"""
        self.log_message("\n💤 DESLIGANDO PC AGORA...")
        
        if os.name == 'nt':  # Windows
            os.system("shutdown /s /t 10")
        else:  # Linux/Mac
            os.system("sudo shutdown -h now")
    
    def run(self):
        """Inicia interface"""
        self.root.mainloop()


if __name__ == "__main__":
    app = VideoAutomationGUI()
    app.run()
