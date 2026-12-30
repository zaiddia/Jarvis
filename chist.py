"""12.156: reconocer un «shhh» mientras Jarvis habla. Lógica pura: sin internet, sin IA y sin guardar audio.

Un «shhh» es un soplo largo y parejo: casi toda su energía está en los agudos (2,5 a 7,5 kHz), no tiene tono y dura bastante
más que la «s» de una palabra. El ruido que ya estaba (ventilador, lluvia) no cuenta: tiene que aparecer de golpe.
"""
MARCO = 512                     # 32 ms a 16 kHz
SEGUIDOS = 14                   # unos 0,45 s
FUERZA = 0.008                  # por debajo es un ruido lejano


class Oido:
    def __init__(self):
        import numpy as np
        self.np = np
        self.vent = np.hanning(MARCO)
        f = np.fft.rfftfreq(MARCO, 1 / 16000)
        self.agudo, self.voz = (f >= 2500) & (f <= 7500), (f >= 120) & (f < 1500)
        self.reset()

    def reset(self):
        self.resto = b""
        self.seg, self.huecos, self.fondo, self.fuera = 0, 0, None, 0

    def feed(self, data):
        """data: audio de 16 bits, mono, 16 kHz. → True una vez, cuando oye el «shhh» completo."""
        np = self.np
        self.resto += data
        n = len(self.resto) // (MARCO * 2)
        if not n:
            return False
        x = np.frombuffer(self.resto[:n * MARCO * 2], dtype=np.int16).astype("float32").reshape(n, MARCO) / 32768.0
        self.resto = self.resto[n * MARCO * 2:]
        p = np.abs(np.fft.rfft(x * self.vent, axis=1)) ** 2 + 1e-12
        hubo = False
        for i in range(n):
            ag, vo, tot = float(p[i][self.agudo].sum()), float(p[i][self.voz].sum()), float(p[i][1:].sum())
            banda = p[i][self.agudo]
            pico = float(banda.max() / ag)              # un soplo reparte su energía; un pitido la junta en una nota
            fuerza = float((ag / tot) ** 0.5 * np.sqrt((x[i] ** 2).mean()))
            nuevo = self.fondo is None or fuerza > self.fondo * 3
            if fuerza > FUERZA and ag > 0.6 * tot and ag > 2 * vo and pico < 0.15 and nuevo:
                self.seg += 1
                self.huecos = 0
            else:
                self.huecos += 1
                if self.huecos > 1:                    # un marco flojo se perdona
                    self.seg = 0
                self.fondo = fuerza if self.fondo is None else self.fondo * 0.95 + min(fuerza, self.fondo * 4 + 0.001) * 0.05
            if self.seg == SEGUIDOS:
                hubo = True
            elif self.seg > SEGUIDOS * 7:              # tres segundos seguidos: es un ruido, no un «shhh»; ya es parte del fondo
                self.fondo, self.seg = fuerza, 0
        return hubo


__all__ = ["Oido", "MARCO", "SEGUIDOS"]
