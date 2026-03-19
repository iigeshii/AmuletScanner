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
- matplotlib
- numpy
- amulet-core (requires build tools on Windows)

---

## ⚙️ Windows Setup (Amulet-Core)

### 1. Install MSVC Build Tools

Download:
https://visualstudio.microsoft.com/visual-cpp-build-tools/

Select:
- ✅ C++ build tools
- ✅ Windows 10 SDK
- ✅ CMake tools for Windows

---

### 2. Open Developer Command Prompt

Use:
```
x64 Native Tools Command Prompt for VS 2022
```

OR run:
```
"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars32.bat"
```

---

### 3. Create Virtual Environment (Recommended)

```
python -m venv amulet_env
amulet_env\Scripts\activate
```

---

### 4. Install NumPy First

```
pip install numpy==1.26.4
python -m pip install --upgrade pip
```

---

### 5. Install Amulet

```
pip install amulet-core
```

---

### 6. Test Installation

Create `check_chunks.py`:

```python
from amulet.api.level import load_level

world = load_level("path/to/your/bedrock/world")
print("Overworld chunks:", len(list(world.dimensions[0].all_chunk_coords())))
world.close()
```

Run:

```
python check_chunks.py
```

---

## ⚡ Usage

### Basic

```
python analyze_world.py <world_path>
```

Example:

```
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

Example:

```python
("Gesh's Base", ("circle", ((8800, 2200), 300), 'orange')): "keep"
```

---

## 🧠 How It Works

1. Location filtering protects key areas  
2. Chunk scanning removes natural-only chunks  

---

## 📊 Output Files

```
scan_prune_chunks.txt
scan_unpruned_chunks.txt
```

---

## 🔍 Chunk Analyzer

```
python chunk_block_and_entity_analyzer.py scan_prune_chunks.txt <world_path>
```

---

## ⚠️ Safety

- Works on a copy: `<world_path>_pruned`
- Original world untouched
- Backup recommended

---

## 💡 Workflow

1. Run prune  
2. Inspect results  
3. Adjust rules  
4. Re-run  

---

## 👤 Author

Built by **Gesh**

---

## 📜 License

MIT
