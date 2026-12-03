"""One raw-event definition of the primary chronological acquisition window.

Selection does not inspect RT, accuracy, numeric trial labels, or fit results.
Participant exclusions are applied separately, using the preserved full-task rules.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re

import numpy as np
import pandas as pd

from .common import ReproductionError


PRIMARY_BLOCKS = 10
EVENT_COLUMNS = ["ID", "trialType", "trialNumber", "sequenceNumber", "keypressNumber", "rt", "correct"]
MISSING = {"", "NA", "NaN", "nan", "null", "None", "<NA>"}


@dataclass
class AcquisitionSelection:
    selected: pd.DataFrame
    annotated: pd.DataFrame


def select_acquisition_window(raw, n_blocks=PRIMARY_BLOCKS):
    """Select first N physical acquisition blocks per person in raw event order.

    ``source_session`` distinguishes exports; supplied row order establishes
    chronology. Within a session, blocks start at a training-context change or
    sequence 9 -> 0. trialNumber/new_trialNumber never determine selection.
    The first arithmetic record closes acquisition for that entire session,
    including retention records that reuse a training label. Sequence zero and
    incorrect keys are retained here; original downstream rules decide their use.
    """
    if n_blocks < 1:
        raise ValueError("n_blocks must be positive")
    missing = set(["ID", "trialType", "sequenceNumber", "keypressNumber"]) - set(raw)
    if missing:
        raise ValueError("Raw event fields missing: " + ", ".join(sorted(missing)))
    frame = raw.copy()
    if "source_session" not in frame:
        frame["source_session"] = frame.ID.astype(str).map(lambda x: "session-" + x)
    # Rely on event position, even when original DataFrame indices repeat.
    frame = frame.reset_index(drop=True)
    seq = pd.to_numeric(frame.sequenceNumber, errors="coerce")
    key = pd.to_numeric(frame.keypressNumber, errors="coerce")
    counts, previous, closed = {}, {}, set()
    blocks, phase = [], []
    session_ids = {}
    for session, group in frame.groupby("source_session", sort=False):
        identifiers = {str(i) for i in group.ID if str(i) not in MISSING}
        if len(identifiers) != 1:
            raise ReproductionError(f"Raw session {session} requires exactly one recorded participant identifier")
        session_ids[session] = next(iter(identifiers))
    for i, row in frame.iterrows():
        session = row.source_session
        identifier = session_ids[session]
        label = str(row.trialType).lower()
        declared_phase = str(row.get("phase", "")).lower()
        if (re.search(r"addition|arithmetic|math|retention|post.?test", label)
                or re.search(r"retention|post|test", declared_phase)):
            closed.add(session)
        is_training = "training" in label and not re.search(r"warmup|retention|test", label)
        is_key = pd.notna(seq.iloc[i]) and pd.notna(key.iloc[i])
        is_acquisition = session not in closed and not re.search(r"retention|post|test", declared_phase)
        block = None
        if is_training and is_key and is_acquisition:
            context = "Maze" if "maze" in label else "Melody" if "melody" in label else "Single"
            old = previous.get((identifier, session))
            if old is None or old[0] != context or (old[1] == 9 and seq.iloc[i] == 0):
                counts[identifier] = counts.get(identifier, 0) + 1
            block = counts[identifier]
            previous[(identifier, session)] = (context, seq.iloc[i])
        blocks.append(block)
        phase.append("acquisition" if is_acquisition else "post_acquisition")
    frame["acquisition_block"] = pd.array(blocks, dtype="Int64")
    frame["acquisition_phase"] = phase
    selected = frame[frame.acquisition_block.between(1, n_blocks).fillna(False)].copy()
    return AcquisitionSelection(selected, frame)


def _canonical(value, column):
    value = str(value).strip()
    if value in MISSING:
        return ""
    if column == "correct":
        return {"true": "1", "false": "0", "1.0": "1", "0.0": "0"}.get(value.lower(), value)
    if column in ["trialNumber", "sequenceNumber", "keypressNumber", "rt"]:
        try:
            number = Decimal(value)
            return str(number.normalize()) if number.is_finite() else ""
        except InvalidOperation:
            return value
    return value


def _event_keys(frame):
    values = [tuple(_canonical(v, c) for c, v in zip(EVENT_COLUMNS, row))
              for row in frame[EVENT_COLUMNS].itertuples(index=False, name=None)]
    occurrences = {}
    result = []
    for value in values:
        occurrence = occurrences.get(value, 0)
        occurrences[value] = occurrence + 1
        result.append((*value, occurrence))
    return result


def raw_sessions(directory):
    """Load original exports without parsing/reformatting scientific values."""
    paths = sorted(Path(directory).glob("*.csv"))
    if not paths:
        raise ReproductionError(f"No raw participant exports in {directory}")
    frames = []
    for index, path in enumerate(paths):
        frame = pd.read_csv(path, dtype=str, keep_default_na=False)
        frame["source_session"] = path.name
        frame["source_row"] = np.arange(len(frame))
        frame["source_file_order"] = index
        frames.append(frame)
    all_rows = pd.concat(frames, ignore_index=True)
    # Identity-occurrence indexing is defined in the original import order.
    keys = _event_keys(all_rows)
    all_rows["source_event_key"] = keys
    # Session timestamp, not numeric block label, establishes repeat-session order.
    # Sorting by timestamp only within one participant leaves other import ordering
    # irrelevant to selection; the cleaned scientific values retain their order.
    session_order = {}
    by_person = {}
    for path in paths:
        f = all_rows[all_rows.source_session.eq(path.name)]
        ids = {x for x in f.ID if x not in MISSING}
        if len(ids) != 1:
            raise ReproductionError(f"Ambiguous raw participant: {path.name}")
        match = re.search(r"SESSION_(\d{4}-\d{2}-\d{2})_(\d+)h(\d+)\.(\d+)(?:\.(\d+))?", path.name)
        order = (match[1], *map(int, match.groups()[1:4]), int(match[5] or 0)) if match else None
        by_person.setdefault(next(iter(ids)), []).append((path.name, order))
    ordered_sessions = []
    for sessions in by_person.values():
        if len(sessions) > 1:
            if any(order is None for _, order in sessions):
                raise ReproductionError("Repeated participant sessions need a raw timestamp to establish chronology")
            sessions = sorted(sessions, key=lambda item: item[1])
        ordered_sessions.extend(name for name, _ in sessions)
    session_order = {name: index for index, name in enumerate(ordered_sessions)}
    all_rows["_session_order"] = all_rows.source_session.map(session_order)
    return all_rows.sort_values(["_session_order", "source_row"], kind="stable").drop(columns="_session_order").reset_index(drop=True)


def window_cleaned(raw, cleaned, n_blocks=PRIMARY_BLOCKS):
    """Attach raw selection to an unchanged, already participant-filtered table.

    Keypress values are copied as strings. Only the analysis block identifier is
    replaced with the physical ordinal; original labels remain in a new column.
    """
    raw = raw.copy()
    if "source_event_key" not in raw:
        raw["source_event_key"] = _event_keys(raw)
    selection = select_acquisition_window(raw, n_blocks)
    chosen = {key: (int(block), session, row)
              for key, block, session, row in zip(selection.selected.source_event_key,
                  selection.selected.acquisition_block, selection.selected.source_session,
                  selection.selected.get("source_row", selection.selected.index))}
    cleaned = cleaned.copy().reset_index(drop=True)
    keys = _event_keys(cleaned)
    primary = []
    unmatched = []
    all_raw_keys = set(raw.source_event_key)
    for index, key in enumerate(keys):
        if key not in all_raw_keys and "training" in str(cleaned.iloc[index].trialType).lower():
            unmatched.append(index)
        if key in chosen:
            primary.append((index, *chosen[key]))
    if unmatched:
        raise ReproductionError(f"{len(unmatched)} cleaned training events cannot be mapped exactly to raw provenance")
    indices = [item[0] for item in primary]
    output = cleaned.iloc[indices].copy()
    output["original_new_trialNumber"] = output.new_trialNumber
    output["acquisition_block"] = [item[1] for item in primary]
    output["new_trialNumber"] = output.acquisition_block
    output["source_session"] = [item[2] for item in primary]
    output["source_row"] = [item[3] for item in primary]
    # Numeric RT/accuracy/sequence/keypress values are never transformed.
    assert output.rt.tolist() == cleaned.iloc[indices].rt.tolist()
    assert output.correct.tolist() == cleaned.iloc[indices].correct.tolist()
    return output, selection
