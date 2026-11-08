"""Export original 65-row witnesses, with provenance and a readable comparison.

Outputs are inspection copies only. No source rows, split or training policy change.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
from pathlib import Path

import numpy as np

from .common import ROOT, read_csv, read_json, write_csv, write_json


def export(audit_dir, output):
    audit_dir, output = Path(audit_dir).resolve(), Path(output).resolve()
    if output.exists():
        raise FileExistsError(f"Use a new example output directory: {output}")
    summary = read_json(audit_dir / "audit_summary.json")
    provenance = read_json(audit_dir / "provenance_review.json")
    inventory = read_csv(audit_dir / "data_manifest.csv")
    by_source = {r["source_file"]: r for r in inventory}
    witness = next(g for g in provenance["witnesses"]
                   if g["anchor"]["source_file"] == "Ecobee_Thermostat/mirai_attacks/syn.csv")
    refs = [witness["anchor"], *[dict(source_file=c["source_file"], row_index=c["row_index"])
                                for c in witness["comparisons"]]]
    source_root = Path(summary["data_root"])
    output.mkdir(parents=True)
    radius, probe_radius = 32, 1000
    blocks, probes, records, sources = [], [], [], []
    for ref in refs:
        path = source_root / ref["source_file"]
        audited = by_source[ref["source_file"]]
        before = path.stat()
        if before.st_size != int(audited["bytes"]) or before.st_mtime_ns != int(audited["mtime_ns"]):
            raise ValueError(f"Source has changed since audit: {path}")
        center = ref["row_index"]
        start, stop = center - probe_radius, center + probe_radius + 1
        if start < 0:
            raise ValueError("Probe requires sufficient preceding rows")
        probe = []
        with path.open("rb") as f:
            header_bytes = f.readline()
            columns = next(csv.reader([header_bytes.decode("utf-8-sig").strip()]))
            for index, line in enumerate(f):
                if start <= index < stop:
                    probe.append(line)
                if index >= stop - 1:
                    break
        if len(probe) != 2 * probe_radius + 1:
            raise ValueError("Incomplete source window")
        after = path.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError("Source changed while exporting")
        block = probe[probe_radius - radius:probe_radius + radius + 1]
        probes.append([line.rstrip(b"\r\n") for line in probe])
        blocks.append([line.rstrip(b"\r\n") for line in block])
        filename = f"{audited['device_id']}__mirai_syn__65_rows.csv"
        raw_output = header_bytes + b"".join(block)
        (output / filename).write_bytes(raw_output)
        source = dict(source_file=ref["source_file"], device_id=audited["device_id"],
                      binary_label=int(audited["label"]), class_id=audited["class_id"],
                      center_row_index=center, first_row_index=center - radius,
                      last_row_index=center + radius, first_csv_line=center - radius + 2,
                      last_csv_line=center + radius + 2, rows=65, features=len(columns),
                      excerpt_file=filename, excerpt_sha256=hashlib.sha256(raw_output).hexdigest(),
                      original_file_sha256=audited["sha256"])
        sources.append(source)
        for offset, line in zip(range(-radius, radius + 1), block):
            values = next(csv.reader([line.decode("utf-8").strip()]))
            assert len(values) == 115
            record = dict(device_id=audited["device_id"], source_file=ref["source_file"],
                          row_index=center + offset, csv_line=center + offset + 2, relative_offset=offset,
                          label=int(audited["label"]), class_id=audited["class_id"],
                          raw_row_sha256=hashlib.sha256(line.rstrip(b"\r\n")).hexdigest())
            record.update(zip(columns, values))
            records.append(record)
    assert all(block == blocks[0] for block in blocks[1:]), "Original 65-row witness must match"
    numeric = np.loadtxt(io.BytesIO(b"\n".join(blocks[0])), delimiter=",", ndmin=2)
    probe_matches = [sum(a == b for a, b in zip(probes[0], other)) for other in probes[1:]]
    offsets = list(range(-probe_radius, probe_radius + 1))
    common = np.array([all(probes[0][i] == other[i] for other in probes[1:]) for i in range(len(offsets))])
    left = right = probe_radius
    while left > 0 and common[left - 1]:
        left -= 1
    while right < len(common) - 1 and common[right + 1]:
        right += 1
    selected_features = ["MI_dir_L5_weight", "MI_dir_L5_mean", "MI_dir_L5_variance", "HH_L5_covariance"]
    comparison = []
    for i, offset in enumerate(range(-radius, radius + 1)):
        raw_values = next(csv.reader([blocks[0][i].decode()]))
        item = dict(offset=offset)
        item.update({source["device_id"] + "_csv_line": source["center_row_index"] + offset + 2 for source in sources})
        item.update(all_115_features_equal=True)
        item.update({name: raw_values[columns.index(name)] for name in selected_features})
        comparison.append(item)
    duplicates = read_json(audit_dir / "duplicate_report.json")
    totals = dict(benign_only=0, attack_only=0, mixed_benign_attack=0)
    for group in duplicates["cross_file_groups"]:
        rows = [inventory[i] for i in group["file_ids"]]
        if len({r["device_id"] for r in rows}) < 2:
            continue
        labels = {int(r["label"]) for r in rows}
        category = "benign_only" if labels == {0} else "attack_only" if labels == {1} else "mixed_benign_attack"
        totals[category] += group["fingerprint_groups"]
    write_csv(output / "all_three_devices_195_rows.csv", records)
    write_csv(output / "comparison_65_rows.csv", comparison)
    report = dict(kind="original_data_excerpt_not_model_prediction", label_source="family and filename from audited manifest",
                  example_label=1, example_class="mirai_syn", original_rows_modified=False,
                  row_index_base=0, csv_line_offset=2, sources=sources,
                  rows_per_excerpt=65, all_115_features_equal_at_each_offset=True,
                  unique_raw_rows_in_65=len(set(blocks[0])),
                  varying_features_in_65=int(np.sum(np.ptp(numeric, axis=0) != 0)),
                  probe_radius=probe_radius, probe_rows_per_source=len(probes[0]),
                  probe_equal_rows_per_comparison=probe_matches,
                  contiguous_equal_rows_in_probe=right - left + 1,
                  contiguous_offset_bounds_in_probe=[offsets[left], offsets[right]],
                  maximal_matching_sequence_length_established=not (left == 0 or right == len(common) - 1),
                  cross_device_duplicate_fingerprint_groups_by_labels=totals,
                  caveat="65 was the inspected window size, not a count of all duplicate rows or events. "
                         "Dataset attack labels are not an independent forensic finding. "
                         "Raw equality shows shared feature sequences, not physical capture provenance.")
    write_json(output / "example_summary.json", report)
    lines = ["# ตัวอย่างข้อมูลซ้ำ 65 แถว", "", "ข้อมูลจากไฟล์โจมตี `mirai_attacks/syn.csv`: label=1, class=mirai_syn ตามชื่อไฟล์ของชุดข้อมูล ไม่ใช่ผลทำนายโมเดล", "",
             "65 คือขนาดหน้าต่างที่เลือกมาตรวจ ไม่ใช่จำนวนข้อมูลซ้ำทั้งหมด ตรวจทุกแถวครบ 115 คอลัมน์ ไม่ได้เทียบเฉพาะคอลัมน์ในตาราง", "",
             "| อุปกรณ์ | row_index เริ่ม–สิ้นสุด (เริ่ม 0) | บรรทัดใน CSV ต้นฉบับ |", "| --- | ---: | ---: |"]
    for s in sources:
        lines.append(f"| {s['device_id']} | {s['first_row_index']}–{s['last_row_index']} | {s['first_csv_line']}–{s['last_csv_line']} |")
    lines += ["", f"ทั้งสามไฟล์ตัวอย่างมีค่าตรงกันทุกแถว มีค่าลำดับแถวที่แตกต่างกัน {report['unique_raw_rows_in_65']} แบบใน 65 แถว และมี {report['varying_features_in_65']} features ที่เปลี่ยนค่าภายในหน้าต่าง จึงไม่ใช่การทำซ้ำของแถวค่าคงที่เพียงแถวเดียว", "",
              f"ตรวจเพิ่ม ±1,000 แถว: ช่วงต่อเนื่องที่ตรงกันภายในขอบเขตตรวจมี {report['contiguous_equal_rows_in_probe']:,} แถว ยังไม่ยืนยันว่าเป็นความยาวสูงสุดของช่วงซ้ำ", "",
              "## ไฟล์สำหรับดูข้อมูล", ""]
    for s in sources:
        lines.append(f"- [{s['device_id']} — 65 แถว × 115 features](./{s['excerpt_file']})")
    lines += ["- [รวม 195 แถว พร้อม metadata ต้นทาง](./all_three_devices_195_rows.csv)",
              "- [ตารางเทียบ 65 ตำแหน่ง พร้อมเลขบรรทัดสามอุปกรณ์](./comparison_65_rows.csv)", "",
              "ไฟล์รายอุปกรณ์คงข้อความตัวเลขเดิม ส่วนไฟล์รวมมี metadata เพิ่มเพื่อการตรวจ ห้ามนำ metadata เหล่านี้เป็น model input ตัวเลขในตารางด้านล่างปัดเพื่อให้อ่านง่าย ค่าต้นฉบับอยู่ใน CSV", "",
              "## ตัวอย่างค่าทั้ง 65 ตำแหน่ง", "",
              "| offset | CSV line Ecobee | CSV line Simple1002 | CSV line Simple1003 | weight L5 | mean L5 | variance L5 | ครบ 115 ค่าตรงกัน |",
              "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
    for row in comparison:
        nums = [row[s['device_id'] + '_csv_line'] for s in sources]
        lines.append(f"| {row['offset']} | {nums[0]} | {nums[1]} | {nums[2]} | {float(row['MI_dir_L5_weight']):.6f} | {float(row['MI_dir_L5_mean']):.6f} | {float(row['MI_dir_L5_variance']):.6f} | ใช่ |")
    lines += ["", "## ข้อเสนอแนะก่อนฝึก", "",
              "1. เก็บ raw dataset เดิมและหลักฐานไว้ ไม่ลบเฉพาะ 65 แถวนี้ เพราะช่วงซ้ำยาวกว่าหน้าต่างตัวอย่างและยังพบในไฟล์อื่น", 
              "2. วัดจำนวนแถวซ้ำจริงต่อคลาส/อุปกรณ์และต่อบทบาท รวมช่วงต่อเนื่องและ coverage ที่เหลือ ก่อนตัดสินใจ cleaning ขณะนี้สรุปได้เป็นกลุ่มลายนิ้วมือ ไม่ใช่จำนวนแถวที่ควรลบ", 
              "3. งานอ้างประสิทธิภาพกับอุปกรณ์ใหม่ควรกันข้อมูลจากแหล่งบันทึกเดียวกันไว้บทบาทเดียวกัน หากข้อจำกัดนี้ทำให้แบ่ง 6/1/1/1 ไม่ได้ ให้ใช้ข้อมูลบันทึกอิสระเพิ่มหรือเปลี่ยนคำถามวิจัย", 
              "4. ทางเลือกประกอบคือสร้าง protocol v2 สำหรับเฉพาะแถว/บล็อกที่ไม่แชร์ข้ามอุปกรณ์ โดยประกาศกฎ cleaning ทั่วทั้ง dataset ก่อนทดลองและรายงานคลาสที่หายไป ไม่เลือกตัดเฉพาะ test หรือเลือกตามผลโมเดล การตัด exact duplicates อย่างเดียวไม่รับรองว่าช่วงใกล้เคียงเป็นอิสระ", 
              "5. หากต้องการพัฒนา pipeline ต่อ สามารถฝึกเพื่อสำรวจด้วยข้อมูลเดิมได้เมื่อระบุข้อจำกัดชัดเจน แต่ยังไม่ใช้คะแนนนั้นยืนยัน unseen-device ที่ไม่มี leakage ข้อเสนอนี้ยังไม่ได้เปลี่ยนแผนหรือปลดสถานะรอทบทวน", "",
              "หลักแบ่งกลุ่มและป้องกัน leakage: [scikit-learn grouped cross-validation](https://scikit-learn.org/stable/modules/cross_validation.html#cross-validation-iterators-for-grouped-data), [common pitfalls](https://scikit-learn.org/stable/common_pitfalls.html#data-leakage)", ""]
    (output / "EXAMPLE_TH.md").write_text("\n".join(lines), encoding="utf-8")
    print({k: v for k, v in report.items() if k not in ("sources", "caveat")}, flush=True)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, default=ROOT / "results/audit_v1")
    parser.add_argument("--output", type=Path, default=ROOT / "results/duplicate_example_v1")
    args = parser.parse_args()
    export(args.audit, args.output)
