import sys

from PySide6.QtWidgets import QApplication, QMainWindow, QWidget, QHBoxLayout, QLabel, QVBoxLayout, QGridLayout, QDoubleSpinBox, QPushButton, QScrollArea, QSlider, QComboBox
from PySide6.QtCore import Qt

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

import numpy as np
import random

from audio_handler import AudioHandler, QuantumHandler

MAX_HARMONICOS = 20

class Janela(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Visualisador de Harmônicos")
        self.resize(1200, 900) #3:4 goat  

        central = QWidget() #widget central
        self.setCentralWidget(central)
        root = QHBoxLayout(central) # horizontal

        self.controle = AudioHandler(MAX_HARMONICOS)

        self.nome_atual = None

        #parte do matplot

        self.figs = Figure(layout="constrained") #cria onde vai ficar os graficos e nn deixa mexer
        self.canvas = FigureCanvasQTAgg(self.figs) #agora cria onde vai ficar mesmo
        self.grafico_soma, self.grafico_ind = self.figs.subplots(2, 1, sharex=True) #cria os graficos (soma e individual)
        root.addWidget(self.canvas, stretch=3) #adiciona o widget dos graficos na janela
        #isso aqui ja bota todos os graficos na janela, depois tem os metodos que realmente mexem neles

        root.addWidget(self.buildControls(), stretch=2)

        self.buildLines()
        self.onChange()

    def buildLines(self): #esse método basicamente cria os objetos das linhas e os graficos pra poder mexer depois, mas por enquanto eles são vazios
        self.sumline = self.grafico_soma.plot([], [], lw=2.5, color="red")[0] #ele cria uma lista mas eu só preciso de um objeto
        self.harmoniclines = [self.grafico_ind.plot([], [], lw=2)[0] for _ in range(MAX_HARMONICOS)] #ele cria a lista mas tem que reformatar pra só ter MAX_HARMONICOS linhas basicamente

        self.grafico_soma.set_title("Superposição dos Harmônicos")
        self.grafico_ind.set_title("Harmônicos individuais")
        self.grafico_ind.set_xlabel("Posição (x)")

        for ax in (self.grafico_soma, self.grafico_ind):
            ax.grid(True, alpha=0.3) #so cria as grids atras

    def updateGraphs(self, f0, amps, n): #esse método que atualiza os graficos memso
       # periodos = 2/f0 # 1/f é o periodo, eu quero mostrar 2 ent 2/f
        t = self.wave_obj.x_interno
        total = np.zeros_like(t)

        for i, line in enumerate(self.harmoniclines): #enumerate goat cria a index o objeto de linha mesmo no loop
            if i < n: #so quero criar n linhas ne
                y = amps[i] * self.wave_obj.wavefunc[:, i] # aqui que ele faz a funcao mesmo; é uma lista que nem tudo no np
                total += y #comeca a somar tudo
                line.set_data(t, y)
                line.set_visible(True)
                #aqui que desenha a linha mesmo
            else:
                line.set_visible(False)

        self.sumline.set_data(t, total) #faz a mesma coisa so que pro total
        self.grafico_soma.set_xlim(self.wave_obj.x_min, self.wave_obj.x_max)

        maximo = max(np.abs(amps[:n]).sum(), 0.1) * 1.1 #valor maximo da soma dos harmonicos com uma margenzinha
        self.grafico_soma.set_ylim(-maximo, maximo) #define os limites do y

        self.grafico_ind.set_ylim(-1.15, 1.15) #limites do outro

        self.canvas.draw_idle()

    def buildControls(self): #esse aqui vai construir todos os objetos de menu
        panel = QWidget()
        layout = QVBoxLayout(panel) #esse aqui vai ser organizado na vertical

        org = QGridLayout() #vai organizar tudo


        self.wave_obj_box = QComboBox()
        self.wave_obj_box.addItems(QuantumHandler.keys())
        self.wave_obj_box.setPlaceholderText("Nenhuma")

        self.wave_obj_label = QLabel("Função de Potencial:")

        org.addWidget(self.wave_obj_label, 0, 0)
        org.addWidget(self.wave_obj_box, 0, 1)

        #def numero de harmonicos
        self.harmonicos_slider = QSlider(Qt.Horizontal)
        self.harmonicos_slider.setTickPosition(QSlider.TicksBelow)
        self.harmonicos_slider.setTickInterval(1)
        self.harmonicos_slider.setRange(1, MAX_HARMONICOS)
        self.harmonicos_slider.setValue(5)

        self.harmonicos_label = QLabel(f"Harmônicos: ({self.harmonicos_slider.value()})")

        org.addWidget(self.harmonicos_label, 1, 0)
        org.addWidget(self.harmonicos_slider, 1, 1)

        #def f0
        self.f0_spiner = QDoubleSpinBox()
        self.f0_spiner.setRange(20, 2000)
        self.f0_spiner.setValue(220)
        self.f0_spiner.setSuffix(" Hz") #goat

        org.addWidget(QLabel("Tom Fundamental:"), 2, 0)
        org.addWidget(self.f0_spiner, 2, 1)

        #def volume
        self.vol_slider = QSlider(Qt.Horizontal)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(30)

        org.addWidget(QLabel("Volume:"), 3, 0)
        org.addWidget(self.vol_slider, 3, 1)

        self.play = QPushButton("Tocar")
        self.play.setCheckable(True)

        layout.addLayout(org)
        layout.addWidget(self.play)

        #grid pra todos/cada harmonico
        grid = QGridLayout()
        grid.addWidget(QLabel("#"), 0, 0)
        grid.addWidget(QLabel("Amplitude"), 0, 1)

        #pra cada harmonico agora
        self.labels, self.amplitudes_spiners = [], []
        for i in range(MAX_HARMONICOS):

            label = QLabel(f"Harmônico {i+1}")

            amp = QDoubleSpinBox()
            amp.setRange(-1.0, 1.0)
            amp.setSingleStep(0.05)
            amp.setDecimals(2)
            if i == 0:
                amp.setValue(1)
            else:
                amp.setValue(random.random())

            grid.addWidget(label, i + 1, 0)
            grid.addWidget(amp, i+1, 1)

            self.labels.append(label)
            self.amplitudes_spiners.append(amp)

        container = QWidget()
        container.setLayout(grid)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(container)
        layout.addWidget(scroll)

        for s in self.amplitudes_spiners:
            s.valueChanged.connect(self.onChange)
        self.harmonicos_slider.valueChanged.connect(self.onChange)
        self.f0_spiner.valueChanged.connect(self.onChange)
        self.vol_slider.valueChanged.connect(self.onChange)
        self.wave_obj_box.currentIndexChanged.connect(self.onChange)

        self.play.toggled.connect(self.toggleAudio)

        return panel #retorna todas as coisas que vao ser colocadas no init

    def onChange(self, *_):
        number = self.harmonicos_slider.value()
        f0 = self.f0_spiner.value()
        amps = np.array([s.value() for s in self.amplitudes_spiners])

        for i in range(MAX_HARMONICOS):
            #ativa só os que tem q ativar
            ativar = i < number
            self.amplitudes_spiners[i].setEnabled(ativar)
            self.labels[i].setEnabled(ativar)
        amps[number:] = 0.0

        nome = self.wave_obj_box.currentText()
        if nome != self.nome_atual:
            self.nome_atual = nome
            self.wave_obj = QuantumHandler[nome]
            self.controle.set_wave(self.wave_obj)


        self.controle.f0 = f0
        self.controle.amps = amps
        self.controle.volume = self.vol_slider.value() / 100
        self.harmonicos_label.setText(f"Harmônicos: ({self.harmonicos_slider.value()})")

        self.updateGraphs(f0, amps, number)

    def toggleAudio(self, sim):
        if sim:
            self.controle.start()
            self.play.setText("Parar")
        else:
            self.controle.stop()
            self.play.setText("Tocar!")

    def closeEvent(self, event):
        self.controle.stop()
        super().closeEvent(event)    


            
if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = Janela()
    win.show()
    sys.exit(app.exec())

