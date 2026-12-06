"""Vista integrada dos quatro estágios para um ciclo do T1."""

from __future__ import annotations

from manim import Arrow, Rectangle, RoundedRectangle, VGroup

from rainv import theme
from rainv.utils.rv32 import decode
from rainv.utils.text import styled


def _bits(values):
    return "".join("1" if x else "0" for x in reversed(values))


class FullPipelineView(VGroup):
    """Um estado amostrado; a fila é uma faixa entre Fetch e Issue."""

    X = (-4.95, -1.7, 1.55, 4.8)
    COLORS = (theme.ST_FETCH, theme.ST_ISSUE, theme.ST_EXEC, theme.ST_MEMWB)
    TITLES = ("Fetch", "Decode/Issue", "Execute", "Memory/Writeback")

    def __init__(self, row: dict, program: dict[int, int], retired: int):
        super().__init__()
        self.cycle = row["cycle"]
        self.retired = retired
        self.stages = VGroup()
        self.lanes = VGroup()
        for stage, (x, color, title) in enumerate(zip(self.X, self.COLORS, self.TITLES)):
            frame = RoundedRectangle(width=2.76, height=3.35, corner_radius=0.12,
                                     stroke_color=color, stroke_width=2,
                                     fill_color=theme.SURFACE, fill_opacity=1).move_to([x, 0.55, 0])
            label = styled(title, "label", theme.TEXT).move_to([x, 2.52, 0])
            self.stages.add(VGroup(frame, label))
            lane_group = VGroup()
            for lane in range(4):
                pc, valid, killed = self._lane(row, stage, lane)
                if valid:
                    word = program.get(pc, 0x00000013)
                    op = decode(word, pc).short()
                    line = f"L{lane} {pc:02X} {op}"
                    if killed:
                        line += "  ×"
                    elif stage == 1 and not row["issue"]["valid"][lane]:
                        line += "  ·"
                else:
                    line = f"L{lane}  ·"
                col = theme.TEXT_DIM if killed else (color if valid else theme.TEXT_DIM)
                text = styled(line, "mono_small", col)
                if text.width > 2.55:
                    text.scale_to_fit_width(2.55)
                text.move_to([x, 1.75 - lane * 0.72, 0])
                lane_group.add(text)
            self.lanes.add(lane_group)
        self.queue = VGroup()
        for i in range(8):
            occupied = i < row["queue"]["occupancy"]
            cell = Rectangle(width=0.34, height=0.27, stroke_color=theme.ST_QUEUE,
                             stroke_width=1.5, fill_color=theme.ST_QUEUE,
                             fill_opacity=0.75 if occupied else 0.06)
            cell.move_to([-3.325, 1.63 - i * 0.32, 0])
            self.queue.add(cell)
        self.queue.add(styled("FILA 8", "mono_small", theme.ST_QUEUE).scale(0.8).move_to([-3.325, -1.22, 0]))
        self.connectors = VGroup(*[
            Arrow([left + 1.39, -1.28, 0], [right - 1.39, -1.28, 0],
                  buff=0.03, color=theme.TEXT_DIM, stroke_width=2,
                  max_tip_length_to_length_ratio=0.3)
            for left, right in zip(self.X[1:3], self.X[2:4])
        ])
        self.add(self.stages, self.connectors, self.queue, self.lanes)
        self.status = VGroup()
        masks = styled(f"issue {_bits(row['issue']['valid'])}   kill {_bits(row['branch']['kill_mask'])}",
                       "mono_small", theme.TEXT_DIM).move_to([0, -1.65, 0])
        self.status.add(masks)
        count = styled(f"aposentadas {retired:02d}", "code", theme.ST_MEMWB)
        count.move_to([4.6, -1.65, 0])
        self.status.add(count)
        forwarded = []
        f = row["x_forward"]
        for source, hits, regs, values in (("rs1", f["hit_rs1"], row["x_decode"]["rs1"], f["rs1_value"]),
                                           ("rs2", f["hit_rs2"], row["x_decode"]["rs2"], f["rs2_value"])):
            for lane, hit in enumerate(hits):
                if hit and row["issue"]["valid"][lane]:
                    forwarded.append(f"L{lane} {source}:x{regs[lane]}={values[lane]}")
        if forwarded:
            label = styled("forwarding  " + "  ·  ".join(forwarded), "mono_small", theme.SIG_FORWARD)
            if label.width > 11.5:
                label.scale_to_fit_width(11.5)
            label.move_to([0, -1.98, 0])
            self.status.add(label)
        self.add(self.status)

    @staticmethod
    def _lane(row, stage, lane):
        if stage == 0:
            pc = row["fetch"]["pc"] + 4 * lane
            return pc, bool(row["x_fetch"]["push"][lane]), False
        if stage == 1:
            return row["window"]["pc"][lane], bool(row["window"]["valid"][lane]), bool(row["branch"]["mispredict"] and row["issue"]["valid"][lane])
        if stage == 2:
            return row["ex"]["pc"][lane], bool(row["ex"]["valid"][lane]), bool(row["branch"]["kill_mask"][lane])
        return row["retire"]["pc"][lane], bool(row["retire"]["valid"][lane]), False


class CycleTimeline(VGroup):
    def __init__(self, cycle: int):
        super().__init__()
        for c in range(19):
            color = theme.BRAND_CYAN if c == cycle else (theme.TEXT_DIM if c < cycle else theme.GRID)
            t = styled(f"{c:02d}", "mono_small", color).move_to([-5.9 + c * 0.655, -2.32, 0])
            self.add(t)


class RetirementCounter(VGroup):
    def __init__(self, count: int):
        super().__init__(styled(f"{count} aposentadas", "value", theme.ST_MEMWB))


class IPCPanel(VGroup):
    def __init__(self, cycles: int, retired: int):
        super().__init__()
        ipc = retired / cycles
        for y, value, color in ((1.6, f"{retired} instruções aposentadas", theme.ST_MEMWB),
                                (0.8, f"{cycles} ciclos medidos", theme.ST_FETCH),
                                (-0.15, f"IPC = {retired} ÷ {cycles} ≈ {ipc:.2f}".replace(".", ","), theme.TEXT),
                                (-1.15, "largura máxima: 4 por ciclo", theme.TEXT_DIM),
                                (-1.65, "IPC observado neste programa T1", theme.TEXT_DIM)):
            style = "scene_title" if y == -0.15 else "body"
            self.add(styled(value, style, color).move_to([0, y, 0]))


class ProgramProgress(VGroup):
    def __init__(self, program: dict[int, int]):
        super().__init__()
        for i, (pc, word) in enumerate(sorted(program.items())):
            ins = decode(word, pc)
            col = 0 if i < 7 else 1
            r = i if col == 0 else i - 7
            t = styled(f"{pc:02X}  {ins.text(compact=True)}", "mono_small", theme.TEXT)
            if t.width > 5.9:
                t.scale_to_fit_width(5.9)
            t.move_to([-3.25 + col * 6.6, 2.0 - r * 0.62, 0])
            self.add(t)
