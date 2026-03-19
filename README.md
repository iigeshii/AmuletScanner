# 🧱 Minecraft World Pruner & Chunk Analyzer

A Python toolkit for analyzing and pruning Minecraft Bedrock worlds using intelligent rules, location-based protection, and block/entity scanning.

Safely reduce world size while preserving important builds.

---

## 🚀 Features

- 🌍 Prunes unused chunks from a **copy** of your world
- 📍 Location-based protection (bases, towns, spawn)
- 🧠 Smart detection of player-modified vs natural chunks
- 📊 Real-time visualization of pruning progress
- 🔍 Deep chunk inspection tool (blocks + entities)
- ⚙️ Flexible scan modes and debug options

---

## 📂 Project Structure

```
.
├── analyze_world.py
├── chunk_block_and_entity_analyzer.py
├── block_definitions.py
├── location_rules.py
```

---

## 🛠️ Requirements

- Python 3.9+
- amulet-core
- matplotlib
- numpy

Install:

```bash
pip install amulet-core matplotlib numpy
```

---

## ⚡ Usage

### Basic

```bash
python analyze_world.py <world_path>
```

Example:

```bash
python analyze_world.py "C:\Minecraft\Worlds\MyWorld"
```

---

### 📍 Center-Based Sorting

```
--center-chunk X Z
--center-coords X Z
```

---

### 🔄 Processing Order

```
--farthest
--closest
```

---

### 🌎 Dimension Selection

```
--overworld
--nether
--end
```

---

### ⚙️ Scan Modes

```
--skip-scan
--read-scan-from-file
```

---

### 🧪 Debug Options

```
--debug-pruneable
--debug-nonpruneable
```

---

### 🔒 Protection Radius

```
--keep-radius 1
```

---

## 📍 Location Rules

Defined in `location_rules.py`.

Supports:
- Circles
- Rectangles
- Per-dimension logic

Example:

```python
("Gesh's Base", ("circle", ((8800, 2200), 300), 'orange')): "keep"
```

Options:
- `"keep"` → always preserved
- `"prune"` → always removed
- `"process"` → evaluated by scan

---

## 🧠 How It Works

### 1. Location-Based Filtering
- Keeps important areas
- Applies distance thresholds

### 2. Chunk Scanning
- If only natural blocks → pruned
- If player blocks exist → kept

Natural blocks defined in `block_definitions.py`.

---

## 📊 Output Files

```
scan_prune_chunks.txt
scan_unpruned_chunks.txt
```

---

## 🔍 Chunk Analyzer

Inspect chunks:

```bash
python chunk_block_and_entity_analyzer.py scan_prune_chunks.txt <world_path>
```

Shows:
- Block counts
- Entity counts
- Highlights non-natural content

---

## ⚠️ Safety

- Always works on a copy:
  `<world_path>_pruned`
- Original world is untouched
- Still recommended: backup your world

---

## 💡 Typical Workflow

1. Run pruning:
   ```bash
   python analyze_world.py world --farthest
   ```

2. Inspect results:
   ```bash
   python chunk_block_and_entity_analyzer.py scan_unpruned_chunks.txt world
   ```

3. Adjust rules in:
   - `location_rules.py`
   - `block_definitions.py`

4. Re-run

---

## 🔧 Customization

- Add more natural blocks
- Define protected bases
- Adjust prune/keep thresholds
- Add entity rules

---

## 🧭 Use Cases

- Reduce world size
- Clean exploration areas
- Optimize server performance
- Archive large worlds

---

## 👤 Author

Built by **Gesh**

---

## 📜 License

MIT (or your choice)
