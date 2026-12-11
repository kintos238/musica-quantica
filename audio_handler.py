import numpy as np
import sounddevice as sd
from scipy.linalg import eigh_tridiagonal

SAMPLE_RATE = 44100
TABELA = 2048

unidades = np.arange(TABELA) / TABELA
triangulo = 1 - np.abs(2 * unidades - 1)
sinal = np.where(unidades < 0.5, 1.0, -1.0)

def faz_tabelas(funcao, maxh):
    psi = funcao.T[:maxh]
    xs = np.linspace(0.0, 1.0, psi.shape[1])
    tabelas = np.array([sinal * np.interp(triangulo, xs, p) for p in psi])
    return tabelas / np.abs(tabelas).max(axis=1, keepdims=True)

class AudioHandler:
    def __init__(self, MAXH):
        self.MAXH = MAXH
        self.f0 = 220
        self.amps = np.zeros(self.MAXH)
        self.volume = 0.2
        self.stream = None
        self.theta = 0
        self.ciclos = 0.0
        self.tabelas = np.zeros((MAXH, TABELA))

        self.wavefunc = None

    def set_wave(self, quant):
        self.tabelas = faz_tabelas(quant.wavefunc, self.MAXH)

    def callback(self, outdata, frames, time_info, status):
        f0, amps, volume, tabelas = self.f0, self.amps, self.volume, self.tabelas

        n = np.arange(frames)
        passo = f0 / SAMPLE_RATE
        ciclos = self.ciclos + passo * n

        posicao = (ciclos % 1) * TABELA
        i0 = posicao.astype(np.int64)
        frac = i0 - posicao
        i1 = (i0 + 1) % TABELA
        i0 = i0 % TABELA

        w = tabelas[:, i0] * (1.0 - frac) + tabelas[:, i1] * frac

        soma = (amps[:, None] * w).sum(axis=0)
        norm = max(1.0, np.abs(amps).sum())

        outdata[:, 0] = volume * soma / norm

        self.ciclos = (ciclos[-1] + passo) % 1.0

    def start(self):
        if self.stream is None:
            self.stream = sd.OutputStream(
                samplerate=SAMPLE_RATE, channels=1, dtype="float32",
                callback=self.callback,
            )
            self.stream.start()

    def stop(self):
        if self.stream is not None:
            self.stream.stop()
            self.stream.close()
            self.stream = None

class QuantumStuff:
    def __init__(self, potencial, x_min=-10, x_max=10, N=1200, n_states = 20,name=""):
        self.potencial = potencial
        self.name = name
        self.x_min = x_min
        self.x_max = x_max
        self.divisions = N
        self.n_states = n_states

        self.x = np.linspace(x_min, x_max, N)
        self.dx = self.x[1] - self.x[0]
        self.x_interno = self.x[1:-1]

        self.energies, self.wavefunc = self.solve_schrodinger()

    def solve_schrodinger(self):
        
        valores = self.potencial(self.x_interno)

        diagonal = 1/(self.dx**2) + valores
        lado = np.full(len(self.x_interno) - 1, -1/(2 * self.dx**2))


        energias, autovetores = eigh_tridiagonal(
            diagonal, 
            lado, 
            select="i", 
            select_range=(0, self.n_states-1)
            )

        wavefunc = autovetores / np.sqrt(self.dx)

        grande = np.abs(wavefunc) > 0.05 * np.abs(wavefunc).max(axis=0, keepdims=True)
        primeiro = np.argmax(grande, axis=0)
        sinais = np.sign(wavefunc[primeiro, np.arange(wavefunc.shape[1])])
        wavefunc = wavefunc * sinais[None, :]

        return energias, wavefunc

QuantumHandler = {
    "oscilador harmônico": QuantumStuff(
        (lambda x: 0.5 * x**2), 
        name="oscilador harmônico"),
    "poço de potencial infinito": QuantumStuff(
        (lambda x: 0*x)
        , name="poço de potencial infinito"),
    "poço de potencial finito": QuantumStuff(
        (lambda x: np.where(np.abs(x) < 1.0, 0.0, 20.0)),
        name="poço de potencial finito"
    ),
    "quartico": QuantumStuff(
        (lambda x: x**4),
        name="quartico"
    ),
    "poço duplo": QuantumStuff(
        (lambda x: (x ** 2 - 2) ** 2),
        name="poço duplo"
    ),
    "pösh-teller": QuantumStuff(
        (lambda x: (-15 / np.cosh(x) ** 2)),
        name="posh-teller"
    ),
    "morse": QuantumStuff(
        (lambda x: 10 * (1 - np.exp(-x)) ** 2)
    )
    }


if __name__ == "__main__":
    print(QuantumHandler["harmonic"].wavefunc[:, 0])
