"""EP03 — Decode e Issue: quem pode ir agora?

Roteiro: docs/videos/episodes/03-decode-issue.md (G3 em docs/AUDIT_G3_EP03.md)
Especificação visual: docs/videos/episodes/03-decode-issue-visual.md
Dados: videos/data/t1_decode_issue.json (T1 + front-end + decode/issue, RTL 2d61cd6)

Cada ``scene_NN_*`` segue a linha do tempo absoluta da especificação
(``self.tl.at(t)``). Textos: só de ``CAPTIONS``/``LABELS`` (cópia literal do
roteiro; ``tests/test_ep03.py`` confere). Valores técnicos (PCs, ciclos,
máscaras, campos, ponteiros): só de ``DecodeIssueTrace`` — nenhum literal na
classe da cena. Máscaras derivadas ("prontas", comparações) são recalculadas
pelas fórmulas do RTL e conferidas contra os sinais observados ao carregar o
traço. Valores registrados (fila, Execute, relógio) só mudam nos tiques (M7).
"""

from __future__ import annotations

import numpy as np
from manim import (DOWN, LEFT, RIGHT, UP, AnimationGroup, Create, FadeIn, FadeOut, ReplacementTransform,
                   RoundedRectangle, Scene, Succession, VGroup, there_and_back)

from rainv import theme
from rainv.components.anim import Dim, later
from rainv.components.brand import RainVLogo, SeriesTitle, intro_animations
from rainv.components.caption import CaptionBand
from rainv.components.clock import ClockIndicator
from rainv.components.decode import (FOOTER_Y, HEADER_Y, ROW_Y, BinaryFields, CompareMatrix, DecodeTable,
                                     MaskColumn, PrefixChain, RegisterReadPorts)
from rainv.components.instruction import InstrToken
from rainv.components.pipeline import DataFlowArrow, PipelineMiniMap, StageBlock
from rainv.components.queue import EntryData, QueueBuffer
from rainv.components.registers import BitMask
from rainv.components.verilog import VerilogPanel
from rainv.utils.decode_issue import DecodeIssueTrace, bits, fields
from rainv.utils.storyboard import scene_plan
from rainv.utils.text import styled
from rainv.utils.timing import Timeline

EPISODE = "03"

# Texto na tela — cópia literal do roteiro (chave = cena + letra).
CAPTIONS = {
    "01b": "EP 03 · Decode e Issue: quem pode ir agora?",
    "02a": "A janela: as 4 instruções mais antigas da fila.",
    "02b": "4 decoders extraem registradores, imediato e sinais de controle.",
    "03a": "8 portas de leitura: rs1 e rs2 das 4 lanes juntas.",
    "03b": "x0 sempre vale 0.",
    "04a": "Ciclo 1: nenhuma lê o que outra escreve.",
    "04b": "As 4 são emitidas juntas: issue_valid = 1111",
    "05a": "add x6 lê x5, que add x5 ainda vai calcular.",
    "05b": "Dependência RAW dentro do grupo: raw_group = 0110",
    "06a": "A primeira lane bloqueada segura todas as seguintes.",
    "06b": "O beq está pronto, mas espera: sem ultrapassagens.",
    "06c": "issue_valid = 0001 · issue_count = 1",
    "07a": "A janela avança issue_count posições por ciclo.",
    "07b": "Se nenhuma lane sai, a janela fica parada: stall.",
    "08a": "Decodificar · checar dependências · emitir o prefixo pronto",
    "08b": "Próximo: Execute — quatro ALUs e a hora da verdade",
}
# Rótulos (linhas "Rótulos:" do roteiro).
LABELS = {
    "window": "Janela", "queue": "Fila", "issue": "Decode/Issue", "exec": "Execute",
    "op": "OP", "bank": "Banco de registradores", "zero": "sempre 0",
    "rd": "rd", "rs1": "rs1", "rs2": "rs2", "raw": "raw_group", "ready": "prontas", "valid": "issue_valid",
    "lanes": "L3…L0", "older": "j < l", "waits": "pronta, mas espera",
    "pending": "pending_block: operando ainda não disponível (EP 05)",
    "issued": "emitidas por ciclo", "max": "máximo 4", "cycle": "ciclo",
    "discarded": "0x{a:02X} e 0x{b:02X} são descartadas no ciclo {c}: o beq desvia (EP 04)",
}
# Nome do grupo de opcode da palavra decodificada (RISC-V, tabela de opcodes base).
OPCODE_NAMES = {0b0110011: LABELS["op"]}

# Geometria específica do EP03 (03-decode-issue-visual.md §0); o resto vem dos componentes.
TOKEN_X, FIELD_X, LABEL_X = -5.0, (-3.4, -2.75, -2.1), -6.4
MATRIX_X = (-1.25, -0.75, -0.25)
RAW_X, READY_X, VALID_X = 0.55, 1.75, 3.0
EXEC_X = (4.0, 6.6)
DECODER_FRAME_X = (-6.18, -3.82)
PORT_CHIP_X, PORT_CHIP_DY, BANK_X, BANK_TOP = -3.1, 0.15, 1.0, 2.4
BINARY_LEFT, BINARY_Y = -6.4, -1.55
PANEL_LEFT, PANEL_TOP, PANEL2_LEFT = -6.4, -1.0, 0.4
PANEL6_TOP, AUX6_Y = -1.2, -1.0
QUEUE7_X0 = -5.2
MASK7_X, MASK7_Y = (3.4, 5.6), 1.55
ISSUED7_X, ISSUED7_Y = (3.3, 4.2, 4.8, 5.4, 6.0), (0.3, -0.12)
NOTE7_Y = -0.95
MINIMAP_OUTRO_SCALE, MINIMAP_OUTRO_Y = 2.4, -0.3


def P(x, y):
    return np.array([x, y, 0.0])


class Ep03DecodeIssue(Scene):
    def construct(self):
        self.di = DecodeIssueTrace()
        self._derive()
        self.tl = Timeline(self, EPISODE, scene_plan(EPISODE))
        steps = [self.scene_01_abertura, self.scene_02_janela, self.scene_03_leituras, self.scene_04_independentes,
                 self.scene_05_dependencia, self.scene_06_prefixo, self.scene_07_janela_anda,
                 self.scene_08_encerramento]
        for n, step in enumerate(steps, start=1):
            with self.tl.scene_block(n):
                step()
        self.tl.save()

    # ------------------------------------------------------------------ dados
    def _derive(self):
        """Ciclos de cada cena, a partir do traço (03-decode-issue.md, seções E e F)."""
        di = self.di
        cycles = [r["cycle"] for r in di.doc["cycles"]]
        full = [c for c in cycles if di.window_pcs(c) and di.issue_count(c) == 4]
        self.c_free = full[0]                                   # 1º ciclo com 4 emitidas (todas independentes)
        self.c_raw = next(c for c in cycles if any(di.raw_mask(c)))  # 1º ciclo com RAW no grupo
        if self.c_raw != self.c_free + 1:
            raise ValueError("o roteiro mostra o ciclo com RAW logo depois do ciclo livre")
        self.c_walk = [self.c_raw + 1, self.c_raw + 2]          # cena 7: a janela anda
        self.issued = {c: di.issue_count(c) for c in [self.c_free, self.c_raw, *self.c_walk]}
        # cena 7: as lanes emitidas no último ciclo e descartadas depois (kill_mask do mispredict seguinte)
        last = self.c_walk[-1]
        kill_c = next(c for c in cycles if c > last and di.rec(c)["branch"]["mispredict"])
        killed_pcs = [di.rec(kill_c)["ex"]["pc"][i] for i, k in enumerate(di.rec(kill_c)["branch"]["kill_mask"]) if k]
        if not set(killed_pcs) <= set(di.window_pcs(last)):
            raise ValueError("lanes descartadas não vêm do grupo emitido na cena 7")
        self.discard = (killed_pcs, kill_c)

    def rows(self, c: int):
        return [(ln.text, ln.rd, ln.rs1, ln.rs2) for ln in self.di.lanes(c)]

    # ------------------------------------------------------------------ util
    def fade_all_except(self, *keep, run_time: float = 0.6):
        self.remove(*keep)
        self.add(*keep)
        # Um FadeOut por objeto (ver EP02 / G-10): se outro FadeOut do mesmo play
        # remover um membro de um Group comum, o Manim desmembraria o Group.
        return AnimationGroup(*[FadeOut(m, run_time=run_time) for m in self.mobjects if m not in keep])

    def new_token(self, c: int, lane: int, stage: str = "issue") -> InstrToken:
        ln = self.di.lanes(c)[lane]
        return InstrToken(ln.text, uid=f"{ln.pc:x}", mode="decode", stage=stage, position=P(TOKEN_X, ROW_Y[lane]))

    def decision_tick(self, c: int, table: DecodeTable, exe: StageBlock, run_time: float = 0.7):
        """Tique que encerra o ciclo ``c`` (M7): emitidas → Execute (mesma lane); as demais sobem em ordem (M2);
        as novas entradas da janela surgem embaixo (M1). Confere tudo contra o traço."""
        di = self.di
        issued = di.issue_mask(c)
        n = di.issue_count(c)
        if issued != [i < n for i in range(4)]:
            raise ValueError(f"ciclo {c}: emissão {bits(issued)} não é prefixo")
        if [p for p in di.ex_pcs(c + 1) if p is not None] != di.window_pcs(c)[:n]:
            raise ValueError(f"ciclo {c}: Execute do ciclo {c + 1} ≠ prefixo emitido")
        nxt = di.window_pcs(c + 1)
        if nxt[:len(di.window_pcs(c)) - n] != di.window_pcs(c)[n:]:
            raise ValueError(f"ciclo {c}: as instruções não emitidas não continuam na janela, em ordem")
        anims = [self.clock.tick(), exe.border_flash()]
        anims += [FadeOut(t, shift=RIGHT * 0.6, run_time=0.5) for t in self.exec_tokens]
        new_exec, new_rows = [], [None] * 4
        for lane, tok in enumerate(table.tokens):
            if tok is None:
                continue
            table.token_group.remove(tok)
            if lane < n:
                anims.append(tok.morph(exe.slot(lane, tok.width_u), run_time=run_time, stage="exec", dim=1.0,
                                       highlights=()))
                new_exec.append(tok)
            else:
                anims.append(tok.morph(P(TOKEN_X, ROW_Y[lane - n]), run_time=run_time, dim=1.0, highlights=()))
                new_rows[lane - n] = tok
        appear = []
        for lane in range(4):
            if new_rows[lane] is None and lane < len(nxt):
                new_rows[lane] = self.new_token(c + 1, lane)
                appear.append(later(0.4, new_rows[lane].appear()))
        table.tokens = new_rows
        table.token_group.add(*[t for t in new_rows if t is not None])
        self.exec_tokens = new_exec
        return AnimationGroup(*anims, *appear)

    # ------------------------------------------------------------------ Cena 1
    def scene_01_abertura(self):
        # Roteiro: episodes/03-decode-issue.md, Cena 1 (00:00–00:04)
        tl = self.tl
        logo = RainVLogo()
        title = SeriesTitle(CAPTIONS["01b"])
        falls, build = intro_animations(logo)
        self.minimap = PipelineMiniMap(lit=("issue",))
        tl.play(*[later(t, a) for t, a in falls], *[later(0.85, a) for a in build],
                later(0.3, FadeIn(title, run_time=0.4)))
        # o mini-mapa só entra quando o logotipo sai: na abertura, nada solto em R-TOP
        tl.at(3.7)
        tl.play(FadeOut(logo, title, run_time=0.3), FadeIn(self.minimap, run_time=0.3))

    # ------------------------------------------------------------------ Cena 2
    def scene_02_janela(self):
        # Roteiro: episodes/03-decode-issue.md, Cena 2 (00:04–00:16)
        tl, di = self.tl, self.di
        c = self.c_raw
        self.clock = ClockIndicator(c)
        head, tail = di.pointers(c)
        q = QueueBuffer(head=head, tail=tail, occupancy=di.occupancy(c), label=LABELS["queue"])
        q.remove(q.dest, q.dest_label)
        q.fill([(e.cell, EntryData(di.mnemonic(e.pc), e.pc, e.predicted_taken, e.predicted_target))
                for e in di.entries(c)])
        if [q.entries[(q.head + i) % q.n_cells].data.pc for i in range(4)] != di.window_pcs(c):
            raise ValueError(f"ciclo {c}: janela desenhada ≠ window.pc do traço")
        frame = RoundedRectangle(width=DECODER_FRAME_X[1] - DECODER_FRAME_X[0], height=ROW_Y[0] - ROW_Y[3] + 0.75,
                                 corner_radius=theme.BLOCK_CORNER_RADIUS, stroke_color=theme.ST_ISSUE,
                                 stroke_width=theme.stroke(theme.BLOCK_BORDER_PX), fill_color=theme.SURFACE,
                                 fill_opacity=1).move_to(P(sum(DECODER_FRAME_X) / 2, (ROW_Y[0] + ROW_Y[3]) / 2))
        frame_lbl = styled(LABELS["issue"], "label").next_to(frame, UP, buff=0.12)
        lane_lbls = VGroup(*[styled(f"L{i}", "mono_small", theme.TEXT_DIM).move_to(P(LABEL_X, y))
                             for i, y in enumerate(ROW_Y)])
        self.decoder = VGroup(frame, frame_lbl, lane_lbls)
        self.captions = CaptionBand()
        tl.play(FadeIn(q, self.clock, self.decoder, run_time=0.6))
        tl.at(4.6)
        win = q.window_outline()
        win_lbl = styled(LABELS["window"], "small", theme.ST_QUEUE).move_to(P(win.get_center()[0], q.frame.get_top()[1] + 0.25))
        tl.play(Create(win, run_time=0.5), FadeIn(win_lbl, run_time=0.5), self.captions.add_line(CAPTIONS["02a"]))
        # as 4 entradas da janela vão para os 4 decoders, L0 (head) em cima
        tl.at(6.0)
        self.tokens = []
        moves = []
        for lane in range(4):
            cell = (q.head + lane) % q.n_cells
            tok = self.new_token(c, lane)
            src = q.entries[cell].instr.copy()
            self.tokens.append(tok)
            moves.append(later(0.12 * lane, ReplacementTransform(src, tok, run_time=0.8)))
        tl.play(*moves)
        # a palavra de L0 em binário, separada nos campos
        tl.at(8.0)
        l0 = di.lanes(c)[0]
        ins = di.instr(l0.pc)
        hexw = styled(f"0x{l0.word:08x}", "value").move_to(P(BINARY_LEFT + 1.0, BINARY_Y))
        meanings = {"rs2": f"x{ins.rs2}", "rs1": f"x{ins.rs1}", "rd": f"x{ins.rd}",
                    "opcode": OPCODE_NAMES.get(l0.word & 0x7F, ""),
                    "funct3": ins.mnemonic}
        binary = BinaryFields(fields(l0.word), meanings, BINARY_LEFT, BINARY_Y)
        if (l0.rd, l0.rs1, l0.rs2) != (ins.rd, ins.rs1, ins.rs2):
            raise ValueError(f"ciclo {c}: campos do decoder ≠ desmontagem de 0x{l0.word:08x}")
        tl.play(self.tokens[0].box.animate(rate_func=there_and_back, run_time=0.5).set_stroke(theme.TEXT),
                FadeIn(hexw, shift=DOWN * 0.2, run_time=0.5))
        tl.at(8.8)
        tl.play(ReplacementTransform(hexw, VGroup(binary.frames, binary.bitrows), run_time=1.2))
        tl.at(10.1)
        tl.play(AnimationGroup(*[FadeIn(n, run_time=0.3) for n in binary.names], lag_ratio=0.25),
                self.captions.add_line(CAPTIONS["02b"]))
        tl.at(11.2)
        panel = VerilogPanel("instruction_decoder.v", 21, 23, anchor="assign rs1", left=PANEL2_LEFT, top=PANEL_TOP,
                             highlight_color=theme.ST_ISSUE, ligatures=False)
        tl.play(AnimationGroup(*[FadeIn(m, run_time=0.3) for m in binary.meanings], lag_ratio=0.3),
                FadeIn(panel, run_time=0.6))
        tl.at(12.6)
        tl.play(panel.highlight([21, 22, 23]))
        tl.at(15.4)
        tl.play(self.captions.clear(0.6), FadeOut(q, run_time=0.6), FadeOut(win, run_time=0.6),
                FadeOut(win_lbl, run_time=0.6), FadeOut(binary, run_time=0.6), FadeOut(panel, run_time=0.6))

    # ------------------------------------------------------------------ Cena 3
    def scene_03_leituras(self):
        # Roteiro: episodes/03-decode-issue.md, Cena 3 (00:16–00:28)
        tl, di = self.tl, self.di
        c = self.c_raw
        bank = RegisterReadPorts(BANK_X, BANK_TOP, title=LABELS["bank"])
        chips, sources = VGroup(), []
        hdr = VGroup(styled(LABELS["rs1"], "mono_small", theme.TEXT_DIM), styled(LABELS["rs2"], "mono_small",
                                                                                    theme.TEXT_DIM))
        hdr.arrange(DOWN, buff=0.02).move_to(P(PORT_CHIP_X, HEADER_Y + 0.05))
        for ln in di.lanes(c):
            for k, (reg, used) in enumerate(((ln.rs1, ln.rs1 is not None), (ln.rs2, ln.rs2 is not None))):
                if not used:
                    continue
                y = ROW_Y[ln.lane] + (PORT_CHIP_DY if k == 0 else -PORT_CHIP_DY)
                box = RoundedRectangle(width=0.62, height=0.26, corner_radius=0.05, stroke_color=theme.GRID,
                                       stroke_width=theme.stroke(2), fill_color=theme.SURFACE_2, fill_opacity=1)
                box.move_to(P(PORT_CHIP_X, y))
                chips.add(VGroup(box, styled(f"x{reg}", "mono_small").move_to(box.get_center())))
                sources.append((box.get_right(), reg))
        if len(sources) != 8:
            raise ValueError(f"ciclo {c}: esperadas 8 leituras na janela, há {len(sources)}")
        tl.play(FadeIn(bank, run_time=0.6), AnimationGroup(*[FadeIn(ch, run_time=0.4) for ch in chips], lag_ratio=0.1),
                FadeIn(hdr, run_time=0.4))
        tl.at(16.9)
        draw, arrows = bank.read_arrows(sources)
        tl.play(draw, self.captions.add_line(CAPTIONS["03a"]))
        tl.at(19.0)
        tl.play(bank.return_pulses(arrows))
        tl.at(20.4)
        panel = VerilogPanel("register_bank.v", 26, 28, anchor="selected_read != 5'd0", left=PANEL_LEFT,
                             top=PANEL_TOP, highlight_color=theme.ST_ISSUE, ligatures=False)
        tl.play(FadeIn(panel, run_time=0.6), later(0.6, panel.highlight([26])))
        tl.at(22.6)
        zero_lbl = styled(LABELS["zero"], "small", theme.BRAND_CYAN).next_to(bank.cells[0], RIGHT, buff=0.15)
        zero_reads = [a for a, (_, r) in zip(arrows, sources) if r == 0]
        tl.play(bank.highlight(0), FadeIn(zero_lbl, run_time=0.4),
                *[a.animate(run_time=0.4).set_stroke(theme.BRAND_CYAN).set_fill(theme.BRAND_CYAN) for a in zero_reads],
                panel.highlight([28]), self.captions.add_line(CAPTIONS["03b"]))
        tl.at(27.4)
        tl.play(self.captions.clear(0.6), self.fade_all_except(self.minimap, self.clock))

    # ------------------------------------------------------------------ Cena 4
    def scene_04_independentes(self):
        # Roteiro: episodes/03-decode-issue.md, Cena 4 (00:28–00:40)
        tl, di = self.tl, self.di
        c = self.c_free
        self.table = table = DecodeTable(self.rows(c), TOKEN_X, FIELD_X, LABEL_X,
                                         headers=(LABELS["rd"], LABELS["rs1"], LABELS["rs2"]))
        self.exe = exe = StageBlock("exec", *EXEC_X, label=LABELS["exec"])
        self.exec_tokens = []
        self.matrix = CompareMatrix(MATRIX_X, footer=LABELS["older"])
        tl.play(self.clock.jump_to(c), FadeIn(table, exe, run_time=0.6),
                FadeIn(self.matrix.headers, self.matrix.grid, self.matrix.footer, run_time=0.6))
        tl.at(28.8)
        tl.play(self.matrix.evaluate(di.compare(c), run_time=0.4), duration=1.0)
        tl.at(30.0)
        raw = MaskColumn(LABELS["raw"], di.raw_mask(c), RAW_X, on_color=theme.SIG_STALL)
        legend = styled(LABELS["lanes"], "small", theme.TEXT_DIM).next_to(raw.word, DOWN, buff=0.06)
        tl.play(FadeIn(raw, run_time=0.5), FadeIn(legend, run_time=0.5), self.captions.add_line(CAPTIONS["04a"]))
        tl.at(33.0)
        valid = MaskColumn(LABELS["valid"], di.issue_mask(c), VALID_X)
        tl.play(FadeIn(valid, run_time=0.5), self.captions.add_line(CAPTIONS["04b"]))
        # tique: as 4 vão juntas para Execute, cada uma na sua lane; a janela do ciclo seguinte é decodificada
        tl.at(36.0)
        nxt = c + 1
        tl.play(self.decision_tick(c, table, exe), exe.activate(),
                later(0.4, table.set_fields(self.rows(nxt))),
                FadeOut(raw, run_time=0.4), FadeOut(legend, run_time=0.4), FadeOut(valid, run_time=0.4),
                FadeOut(self.matrix.signs_group, run_time=0.4), self.captions.clear(0.4))

    # ------------------------------------------------------------------ Cena 5
    def scene_05_dependencia(self):
        # Roteiro: episodes/03-decode-issue.md, Cena 5 (00:40–00:58)
        tl, di, table = self.tl, self.di, self.table
        c = self.c_raw
        # fora de foco (M10): o grupo do ciclo anterior em Execute
        matrix = CompareMatrix(MATRIX_X, footer=LABELS["older"])
        self.remove(self.matrix.grid)
        self.add(matrix.grid)
        self.remove(self.matrix.headers, self.matrix.footer)
        self.add(matrix.headers, matrix.footer)
        self.matrix = matrix
        self.raw = MaskColumn(LABELS["raw"], [False] * 4, RAW_X, on_color=theme.SIG_STALL)
        self.legend = styled(LABELS["lanes"], "small", theme.TEXT_DIM).next_to(self.raw.word, DOWN, buff=0.06)
        tl.play(*[t.morph(run_time=0.5, ghost=True) for t in self.exec_tokens], self.exe.deactivate(),
                FadeIn(self.raw, self.legend, run_time=0.5))
        self.deps = VGroup()
        times = (40.8, 43.0)
        for k, lane in enumerate([ln.lane for ln in di.lanes(c) if ln.raw]):
            producer, reg = di.raw_producer(c, lane)
            field = "rs1" if di.lanes(c)[lane].rs1 == reg else "rs2"
            tl.at(times[k])
            start = table.anchor(producer, "rd", "bottom") + DOWN * 0.03
            end = table.anchor(lane, field, "top") + UP * 0.03
            arrow = DataFlowArrow(start, end, kind="dependency", angle=0.6)
            self.deps.add(arrow)
            anims = [table.mark(producer, "rd"), table.mark(lane, field), later(0.3, Create(arrow, run_time=0.8))]
            if k == 0:
                anims.append(self.captions.add_line(CAPTIONS["05a"]))
            tl.play(*anims)
        tl.at(45.0)
        tl.play(self.matrix.evaluate(di.compare(c), run_time=0.4), duration=1.0)
        # raw_group acende bit a bit (só os que mudam: M9)
        tl.at(46.8)
        target = di.raw_mask(c)
        steps, cur = [], [False] * 4
        for lane in range(4):
            if target[lane]:
                cur = cur[:lane] + [True] + cur[lane + 1:]
                steps.append(self.raw.set_bits(list(cur), run_time=0.4))
        tl.play(Succession(*steps), later(0.5, self.captions.add_line(CAPTIONS["05b"])))
        # o beq: não escreve registrador e só lê x0 — a linha dele não tem "="
        tl.at(50.0)
        row = [self.matrix.boxes[(j, 3)] for j in range(3)]
        tl.play(*[b.animate(rate_func=there_and_back, run_time=0.8).set_stroke(theme.TEXT) for b in row],
                *[table.cell(3, f).animate(rate_func=there_and_back, run_time=0.8).set_stroke(theme.TEXT)
                  for f in ("rd", "rs1", "rs2")])
        tl.at(51.6)
        self.panel = VerilogPanel("dependency_checker.v", 25, 26, anchor="for (j = 0; j < l", left=PANEL_LEFT,
                                  top=PANEL_TOP, highlight_color=theme.SIG_STALL, ligatures=False)
        tl.play(FadeIn(self.panel, run_time=0.6), later(0.6, self.panel.highlight([26])),
                later(0.6, self.matrix.footer.animate(rate_func=there_and_back, run_time=0.8).scale(1.2)))
        tl.at(57.4)
        tl.play(self.captions.clear(0.6), FadeOut(self.panel, run_time=0.6))

    # ------------------------------------------------------------------ Cena 6
    def scene_06_prefixo(self):
        # Roteiro: episodes/03-decode-issue.md, Cena 6 (00:58–01:14)
        tl, di, table = self.tl, self.di, self.table
        c = self.c_raw
        lanes = di.lanes(c)
        ready = MaskColumn(LABELS["ready"], [False] * 4, READY_X, header_style="small")
        tl.play(Dim(self.matrix, 0.5, run_time=0.5), FadeIn(ready, run_time=0.5))
        tl.at(58.6)
        tl.play(ready.set_bits(di.ready(c), run_time=0.5))
        # cadeia consumed: L0 → L1 → L2 → L3
        tl.at(60.0)
        valid = MaskColumn(LABELS["valid"], [False] * 4, VALID_X)
        chain = PrefixChain(valid)
        tl.play(FadeIn(valid, chain, run_time=0.5))
        tl.at(60.8)
        run, lock = chain.run(di.ready(c), [ln.consumed for ln in lanes])
        blocked = next(ln.lane for ln in lanes if not ln.consumed)
        tl.play(run, self.captions.add_line(CAPTIONS["06a"]))
        tl.play(valid.set_bits(di.issue_mask(c)))  # as células já acenderam na cadeia: só o rodapé troca
        if bits(valid.bits) != bits(di.issue_mask(c)):
            raise ValueError("coluna issue_valid ≠ traço")
        # M4: a lane bloqueada treme; as seguintes vão a 30 %; a pronta que espera ganha o rótulo
        tl.at(62.6)
        waiting = [ln for ln in lanes if ln.valid and ln.lane > blocked]
        ready_waiting = [ln for ln in waiting if ln.ready]
        wait_lbl = styled(LABELS["waits"], "small", theme.SIG_STALL).move_to(P(TOKEN_X, FOOTER_Y))
        tl.play(table.tokens[blocked].stall_shake(),
                *[later(0.3, table.tokens[ln.lane].morph(run_time=0.4, dim=theme.DIM_OPACITY)) for ln in waiting],
                later(0.6, FadeIn(wait_lbl, run_time=0.4)),
                *[later(0.6, ready.boxes[ln.lane].animate(rate_func=there_and_back, run_time=0.8).scale(1.15))
                  for ln in ready_waiting])
        tl.at(64.4)
        tl.play(self.captions.add_line(CAPTIONS["06b"]))
        tl.at(65.8)
        panel = VerilogPanel("issue_unit.v", 24, 25, anchor="assign consumed[1] = consumed[0]", left=PANEL_LEFT,
                             top=PANEL6_TOP, highlight_color=theme.ST_ISSUE, ligatures=False)
        aux = styled(LABELS["pending"], "small", theme.TEXT_DIM)
        aux.move_to(P(PANEL_LEFT + aux.width / 2, AUX6_Y))
        if any(di.pending_mask(c)):
            raise ValueError(f"ciclo {c}: a cena supõe pending_block = 0000")
        tl.play(FadeIn(panel, run_time=0.6), FadeIn(aux, run_time=0.6), later(0.6, panel.highlight([25])))
        tl.at(67.4)
        tl.play(self.captions.add_line(CAPTIONS["06c"]))
        # tique → ciclo seguinte: só o prefixo entra em Execute; as demais sobem uma lane, na mesma ordem
        tl.at(70.0)
        tl.play(self.decision_tick(c, table, self.exe), self.exe.activate(),
                later(0.4, table.set_fields(self.rows(c + 1))),
                *[FadeOut(m, run_time=0.4) for m in (self.raw, self.legend, ready, valid, chain, lock, wait_lbl,
                                                     self.deps, self.matrix)])
        tl.at(73.4)
        tl.play(self.captions.clear(0.6), self.fade_all_except(self.minimap, self.clock))

    # ------------------------------------------------------------------ Cena 7
    def scene_07_janela_anda(self):
        # Roteiro: episodes/03-decode-issue.md, Cena 7 (01:14–01:25)
        tl, di = self.tl, self.di
        c0, c1 = self.c_walk
        head, tail = di.pointers(c0)
        q = QueueBuffer(x0=QUEUE7_X0, head=head, tail=tail, occupancy=di.occupancy(c0), label=LABELS["queue"],
                        dest_label=LABELS["exec"], dest_color=theme.ST_EXEC)
        q.fill([(e.cell, EntryData(di.mnemonic(e.pc), e.pc, e.predicted_taken, e.predicted_target))
                for e in di.entries(c0)])
        win = q.window_outline()
        raw = BitMask(LABELS["raw"], di.raw_mask(c0), legend=LABELS["lanes"], cell=0.36).move_to(P(MASK7_X[0], MASK7_Y))
        val = BitMask(LABELS["valid"], di.issue_mask(c0), legend=LABELS["lanes"], cell=0.36).move_to(P(MASK7_X[1], MASK7_Y))
        table = self._issued_table(upto=c0)
        tl.play(FadeIn(q, win, raw, val, table, run_time=0.6))
        tl.at(74.6)
        tl.play(self.captions.add_line(CAPTIONS["07a"]))
        # tique c0 → c1: sai só o prefixo emitido (pop = issue_count); a janela anda isso
        tl.at(76.6)
        push, pop = di.push_pop(c0)
        if pop != di.issue_count(c0) or push != 0:
            raise ValueError(f"ciclo {c0}: pop {pop} ≠ issue_count ou push inesperado")
        h1, t1 = di.pointers(c1)
        q2 = q.tick(pop, [], h1, t1, di.occupancy(c1))
        win2 = q.window_outline()
        tl.play(self.clock.tick(), q2, ReplacementTransform(win, win2, run_time=0.7))
        tl.at(77.6)
        new_cell = self._issued_cell(c1)
        tl.play(raw.set_bits(di.raw_mask(c1)), val.set_bits(di.issue_mask(c1)), FadeIn(new_cell, run_time=0.4))
        tl.at(78.8)
        killed, kill_c = self.discard
        note = styled(LABELS["discarded"].format(a=killed[0], b=killed[1], c=kill_c), "small", theme.TEXT_DIM)
        note.move_to(P(6.61 - note.width / 2, NOTE7_Y))
        tl.play(FadeIn(note, run_time=0.5))
        tl.at(80.4)
        panel = VerilogPanel("issue_unit.v", 39, 39, anchor="assign stall_request", left=PANEL_LEFT, top=PANEL_TOP - 0.2,
                             highlight_color=theme.SIG_STALL, ligatures=False)
        tl.play(FadeIn(panel, run_time=0.6), later(0.6, panel.highlight([39])), self.captions.add_line(CAPTIONS["07b"]))
        tl.at(84.4)
        tl.play(self.captions.clear(0.6), self.fade_all_except(self.minimap))

    def _issued_table(self, upto: int) -> VGroup:
        """Quadro "emitidas por ciclo" (issue_count observado) até o ciclo ``upto``; "máximo 4" embaixo."""
        title = styled(LABELS["issued"], "small", theme.TEXT_DIM)
        g = VGroup(title.move_to(P(ISSUED7_X[0] - 0.55 + title.width / 2, ISSUED7_Y[0] + 0.42)))
        g.add(styled(LABELS["cycle"], "small", theme.TEXT_DIM).move_to(P(ISSUED7_X[0], ISSUED7_Y[0])))
        self._cells7 = {}
        for k, c in enumerate(sorted(self.issued)):
            x = ISSUED7_X[k + 1]
            g.add(styled(str(c), "mono_small", theme.TEXT_DIM).move_to(P(x, ISSUED7_Y[0])))
            if c <= upto:
                g.add(self._issued_cell(c))
        mx = styled(LABELS["max"], "small", theme.TEXT_DIM)
        mx.move_to(P(g[0].get_left()[0] + mx.width / 2, ISSUED7_Y[1] - 0.42))
        g.add(mx)
        return g

    def _issued_cell(self, c: int):
        k = sorted(self.issued).index(c)
        n = self.issued[c]
        color = theme.SIG_OK if n == 4 else theme.SIG_STALL
        return styled(str(n), "value", color).move_to(P(ISSUED7_X[k + 1], ISSUED7_Y[1]))

    # ------------------------------------------------------------------ Cena 8
    def scene_08_encerramento(self):
        # Roteiro: episodes/03-decode-issue.md, Cena 8 (01:25–01:30)
        tl = self.tl
        summary = styled(CAPTIONS["08a"], "scene_title").move_to(P(0, 1.2))
        nxt = styled(CAPTIONS["08b"], "body").move_to(P(0, -1.8))
        tl.play(self.minimap.animate(run_time=0.6).scale(MINIMAP_OUTRO_SCALE).move_to(P(0, MINIMAP_OUTRO_Y)),
                later(0.4, FadeIn(summary, run_time=0.4)))
        tl.at(86.5)
        tl.play(FadeIn(nxt, run_time=0.4),
                self.minimap.boxes["issue"].animate(rate_func=there_and_back, run_time=0.6).scale(1.08))
        tl.at(89.7)
        tl.play(FadeOut(*self.mobjects, run_time=0.3))
