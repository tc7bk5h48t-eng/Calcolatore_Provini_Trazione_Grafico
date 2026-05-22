import math
import sys
import os
import json
import tkinter as tk
from tkinter import ttk, messagebox
import requests
# Per compilare eseguibile dai questoPyInstaller --clean --noconsole --onefile --collect-all matplotlib Calcolatore_Provini_Trazione_Grafico.py comando in terminal python:
#  
 
# Importiamo i componenti di Matplotlib per l'integrazione con Tkinter
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt


def scarica_database_materiali():
    """Scarica o carica localmente il database dei materiali."""
    url = "https://githubusercontent.com"

    def chiave_ordinamento(item):
        return (item[1]["nome"], item[1]["snervamento_mpa"])

    try:
        risposta = requests.get(url, timeout=3)
        if risposta.status_code == 200:
            return dict(sorted(risposta.json().items(), key=chiave_ordinamento))
    except Exception:
        pass
    
    # FORZATURA PERCORSO REALE: Trova la vera cartella dove si trova il file .exe o lo script .py
    if getattr(sys, 'frozen', False):
        # Se è avviato come eseguibile .exe compilato
        cartella_corrente = os.path.dirname(sys.executable)
    else:
        # Se è avviato come script normale da VS Code
        cartella_corrente = os.path.dirname(os.path.abspath(__file__))
        
    nome_file = os.path.join(cartella_corrente, "materiali.json")
    
    # Prova a leggere il file locale
    if os.path.exists(nome_file):
        try:
            with open(nome_file, "r", encoding="utf-8") as f:
                db_locali = json.load(f)
                return dict(sorted(db_locali.items(), key=chiave_ordinamento))
        except Exception:
            pass
            
    return {
        "acciaio_s235": {"nome": "Acciaio S235", "snervamento_mpa": 235, "rottura_mpa": 360}
    }

class CalcolatoreApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Verifica Strutturale con Grafico di Trazione")
        self.root.geometry("1200x600")  # Allarghiamo la finestra per far spazio al grafico
        self.root.resizable(False, True)
        
        self.database_materiali = scarica_database_materiali()
        
        # --- LAYOUT PRINCIPALE (Due Colonne) ---
        self.frame_sinistro = tk.Frame(root, width=380, padx=10, pady=10)
        self.frame_sinistro.pack(side="left", fill="y")
        
        self.frame_destro = tk.Frame(root, padx=10, pady=10)
        self.frame_destro.pack(side="right", fill="both", expand=True)
        
        # --- COLONNA DI SINISTRA: INPUT E RISULTATI ---
        titolo = tk.Label(self.frame_sinistro, text="Analisi della Sollecitazione", font=("Arial", 14, "bold"))
        titolo.pack(pady=5)
        
        frame_fields = tk.Frame(self.frame_sinistro)
        frame_fields.pack(pady=5, fill="x")
        
        tk.Label(frame_fields, text="Materiale:").grid(row=0, column=0, sticky="w", pady=4)
        self.nomi_materiali = [mat["nome"] for mat in self.database_materiali.values()]
        self.combo_materiale = ttk.Combobox(frame_fields, values=self.nomi_materiali, state="readonly")
        self.combo_materiale.grid(row=0, column=1, pady=4, padx=5, sticky="ew")
        self.combo_materiale.set(self.nomi_materiali[0])
        self.combo_materiale.bind("<<ComboboxSelected>>", lambda e: self.disegna_curva_base())

        tk.Label(frame_fields, text="Geometria Sezione").grid(row=1, column=0, sticky="w", pady=4)
        self.combo_geometria = ttk.Combobox(frame_fields, values=["Circolare","Rettangolare"], state="readonly")
        self.combo_geometria.grid(row=1, column=1, pady=4, padx=5, sticky="ew")

        self.lbl_diametro = tk.Label(frame_fields, text="Diametro (mm):")
        self.lbl_diametro.grid(row=2, column=0, sticky="w", pady=4)
        self.entry_diametro = tk.Entry(frame_fields)
        self.entry_diametro.grid(row=2, column=1, pady=4, padx=5, sticky="ew")
        
        tk.Label(frame_fields, text="Forza (N):").grid(row=3, column=0, sticky="w", pady=4)
        self.entry_forza = tk.Entry(frame_fields)
        self.entry_forza.grid(row=3, column=1, pady=4, padx=5, sticky="ew")

        tk.Label(frame_fields, text="Lunghezza provino (mm):").grid(row=4, column=0, sticky="w", pady=4)
        self.entry_lunghezza = tk.Entry(frame_fields)
        self.entry_lunghezza.grid(row=4, column=1, pady=4, padx=5, sticky="ew")

        self.lbl_base = tk.Label(frame_fields, text="Base (mm):")
        self.lbl_base.grid(row=5, column=0, sticky="w", pady=4)
        self.entry_base = tk.Entry(frame_fields)
        self.entry_base.grid(row=5, column=1, pady=4, padx=5, sticky="ew")

        self.lbl_altezza = tk.Label(frame_fields, text="Altezza (mm):")
        self.lbl_altezza.grid(row=6, column=0, sticky="w", pady=4)
        self.entry_altezza = tk.Entry(frame_fields)
        self.entry_altezza.grid(row=6, column=1, pady=4, padx=5, sticky="ew")

        self.combo_geometria.bind("<<ComboboxSelected>>", lambda e: self.aggiorna_campi_interfaccia())
        self.combo_geometria.set("Circolare")
        self.crea_pannello_risultati_grafico()
        self.aggiorna_campi_interfaccia()
    def crea_pannello_risultati_grafico(self):
        btn_calcola = tk.Button(self.frame_sinistro, text="CALCOLA E AGGIORNA", bg="#007ACC", fg="white", font=("Arial", 10, "bold"), command=self.esegui_calcolo)
        btn_calcola.pack(pady=10, fill="x")
        
        self.frame_risultati = tk.LabelFrame(self.frame_sinistro, text=" Risultati ", padx=10, pady=10)
        self.frame_risultati.pack(pady=5, fill="both", expand=True)
        
        self.lbl_area = tk.Label(self.frame_risultati, text="Area sezione: -- mm²", font=("Arial", 9))
        self.lbl_area.pack(anchor="w")
        self.lbl_sigma = tk.Label(self.frame_risultati, text="Sollecitazione: -- MPa", font=("Arial", 9))
        self.lbl_sigma.pack(anchor="w", pady=2)
        self.lbl_allungamento = tk.Label(self.frame_risultati, text="Allungamento: -- mm", font=("Arial", 9))
        self.lbl_allungamento.pack(anchor="w", pady=2)
        self.lbl_lunghezza_effettiva = tk.Label(self.frame_risultati, text="Lunghezza totale: -- mm", font=("Arial", 9))
        self.lbl_lunghezza_effettiva.pack(anchor="w", pady=2)
        self.lbl_esito = tk.Label(self.frame_risultati, text="ESITO: --", font=("Arial", 10, "bold"), fg="grey")
        self.lbl_esito.pack(anchor="w", pady=5)
        
        # --- COLONNA DI DESTRA: GRAFICO MATPLOTLIB ---
        self.fig = Figure(figsize=(5, 4), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.frame_destro)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        
        # Disegna la curva vuota iniziale all'avvio
        self.disegna_curva_base()
    def aggiorna_campi_interfaccia(self):
        tipo = self.combo_geometria.get()
        if tipo == "Circolare":
            self.lbl_diametro.grid(row=2, column=0, sticky="w", pady=4)
            self.entry_diametro.grid(row=2, column=1, pady=4, padx=5, sticky="ew")
            self.lbl_base.grid_remove()
            self.entry_base.grid_remove()
            self.lbl_altezza.grid_remove()
            self.entry_altezza.grid_remove()
        elif tipo == "Rettangolare":
            self.lbl_diametro.grid_remove()
            self.entry_diametro.grid_remove()
            self.lbl_base.grid(row=4, column=0, sticky="w", pady=4)
            self.entry_base.grid(row=4, column=1, pady=4, padx=5, sticky="ew")
            self.lbl_altezza.grid(row=5, column=0, sticky="w", pady=4)
            self.entry_altezza.grid(row=5, column=1, pady=4, padx=5, sticky="ew")

    def ottieni_materiale_selezionato(self):
        nome_selezionato = self.combo_materiale.get()
        for mat in self.database_materiali.values():
            if mat["nome"] == nome_selezionato:
                return mat
        return list(self.database_materiali.values())[0]

    def disegna_curva_base(self, sigma_corrente=None):
        """Disegna la curva caratteristica dello sforzo senza o con il punto di carico."""
        self.ax.cla() # Pulisce l'asse in modo nativo e sicuro
        mat = self.ottieni_materiale_selezionato()
        snervamento = mat["snervamento_mpa"]
        rottura = mat["rottura_mpa"]
        
        # Costruiamo una curva sforzo-deformazione matematica approssimata
        # Tratto elastico (Legge di Hooke): linea retta fino allo snervamento
        eps_elastico = [0.0, 0.002]
        sig_elastico = [0.0, snervamento]
        
        # Tratto plastico: curva parabolica dallo snervamento alla rottura
        eps_plastico = [0.002 + (i * 0.005) for i in range(11)]
        sig_plastico = []
        for e in eps_plastico:
            # Semplice parabola per simulare l'incrudimento del materiale
            fattore = (e - 0.002) / 0.05
            s = snervamento + (rottura - snervamento) * (2 * fattore - fattore ** 2)
            sig_plastico.append(max(s, snervamento))
            
        eps_totale = eps_elastico + eps_plastico
        sig_totale = sig_elastico + sig_plastico
        
        # Disegno delle linee sul grafico
        self.ax.plot(eps_totale, sig_totale, color="#4A90E2", lw=2.5, label="Curva di Trazione")
        self.ax.axhline(snervamento, color="orange", linestyle="--", alpha=0.7, label=f"Snervamento ({snervamento} MPa)")
        self.ax.axhline(rottura, color="red", linestyle="--", alpha=0.7, label=f"Rottura ({rottura} MPa)")
        
        # Posizionamento del marker del carico corrente se calcolato
        if sigma_corrente is not None:
            # Troviamo la coordinata X (deformazione approssimata) corrispondente allo sforzo Y per posizionare il punto
            if sigma_corrente <= snervamento:
                # Tratto lineare (Hooke)
                x_punto = (sigma_corrente / snervamento) * 0.002
                colore_punto = "green"
                label_punto = f"Carico: {sigma_corrente:.1f} MPa (Zona Elastica - Hooke)"
            elif sigma_corrente <= rottura:
                # Tratto plastico approssimato
                rapporto = (sigma_corrente - snervamento) / (rottura - snervamento + 1e-5)
                x_punto = 0.002 + (rapporto * 0.02)
                colore_punto = "orange"
                label_punto = f"Carico: {sigma_corrente:.1f} MPa (Zona Plastica)"
            else:
                # Fuori scala (Rottura avvenuta)
                x_punto = 0.055
                colore_punto = "purple"
                label_punto = f"Carico: {sigma_corrente:.1f} MPa (COLLASSO)"
                
            self.ax.plot(x_punto, min(sigma_corrente, rottura * 1.1), marker="o", markersize=10, color=colore_punto, label=label_punto)
            
        # Grafica e Titoli dinamici
        self.ax.set_title(f"Diagramma Sforzo/Deformazione - {mat['nome']}", fontdict={'fontsize': 11, 'weight': 'bold'})
        self.ax.set_xlabel("Deformazione (ε)")
        self.ax.set_ylabel("Sollecitazione σ (MPa)")
        self.ax.grid(True, linestyle=":", alpha=0.6)
        self.ax.legend(loc="lower right", fontsize=8)
        
        # Imposta i limiti degli assi fissi per non far ballare il grafico
        self.ax.set_ylim(0, rottura * 1.25)
        self.ax.set_xlim(0, 0.06)
        
        # Aggiorna visivamente il canvas di Tkinter
        self.canvas.draw_idle()

    def esegui_calcolo(self):
        try:
            forza = float(self.entry_forza.get())
            lunghezza = float(self.entry_lunghezza.get())
            tipo = self.combo_geometria.get()

            if forza <= 0 or lunghezza <= 0:
                messagebox.showerror("Errore", "Inserisci valori maggiori di zero per forza e lunghezza!")
                return

            if tipo == "Circolare":
                diametro = float(self.entry_diametro.get())
                if diametro <= 0:
                    messagebox.showerror("Errore", "Inserisci un diametro maggiore di zero!")
                    return
                raggio = diametro / 2
                area = math.pi * (raggio ** 2)
            else:
                base = float(self.entry_base.get())
                altezza = float(self.entry_altezza.get())
                if base <= 0 or altezza <= 0:
                    messagebox.showerror("Errore", "Inserisci base e altezza maggiori di zero!")
                    return
                area = base * altezza

            materiale_scelto = self.ottieni_materiale_selezionato()
            snervamento = materiale_scelto["snervamento_mpa"]
            rottura = materiale_scelto["rottura_mpa"]
            sigma = forza / area

            if sigma <= snervamento:
                deformazione = (sigma / snervamento) * 0.002
            elif sigma <= rottura:
                rapporto = (sigma - snervamento) / (rottura - snervamento + 1e-5)
                deformazione = 0.002 + rapporto * 0.02
            else:
                deformazione = 0.055

            allungamento = lunghezza * deformazione
            lunghezza_totale = lunghezza + allungamento

            # Aggiornamento etichette testuali
            self.lbl_area.config(text=f"Area sezione: {area:.2f} mm²")
            self.lbl_sigma.config(text=f"Sollecitazione (Sigma): {sigma:.2f} MPa")
            self.lbl_allungamento.config(text=f"Allungamento: {allungamento:.2f} mm")
            self.lbl_lunghezza_effettiva.config(text=f"Lunghezza totale: {lunghezza_totale:.2f} mm")

            if sigma > rottura:
                self.lbl_esito.config(text="ESITO: CLAMOROSA ROTTURA! ❌", fg="red")
            elif sigma > snervamento:
                self.lbl_esito.config(text="ESITO: DEFORMAZIONE PLASTICA! ⚠️", fg="orange")
            else:
                coeff = snervamento / sigma
                self.lbl_esito.config(text=f"ESITO: REGIONE ELASTICA (OK, Coeff: {coeff:.2f}) ✅", fg="green")

            # Aggiorna dinamicamente il grafico spostando il punto rosso/verde
            self.disegna_curva_base(sigma_corrente=sigma)

        except ValueError:
            messagebox.showerror("Errore di input", "Inserisci numeri validi nei campi geometrici e in lunghezza!")

if __name__ == "__main__":
    finestra_principale = tk.Tk()
    app = CalcolatoreApp(finestra_principale)
    finestra_principale.mainloop()
