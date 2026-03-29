# ⚒️ Minethon v0.1: The Minecraft Fabric Transpiler

[![Version](https://img.shields.io/badge/version-0.1.0--alpha-blue.svg)](https://github.com/YOUR_USERNAME/Minethon)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Fabric-orange.svg)](https://fabricmc.net/)

**Minethon** is an indentation-based Domain Specific Language (DSL) designed for Minecraft modding. It allows players to write mod logic using a clean, Python-like syntax which is then automatically transpiled and compiled into high-performance **Java Fabric code**.

## 🚀 The Vision
Modding Minecraft without the steep Java learning curve. Minethon abstracts the complexity of the Fabric API, letting users focus on logical "When X happens, do Y" interactions.

## ✨ Core Features (v0.1.0)
- **Indentation-Aware Lexer/Parser**: Python-style syntax (no curly braces).
- **Semantic Validator**: Pre-checks items, blocks, and entities against a registry before compilation.
- **Dependency Mapping**: Automatically resolves complex Java references (e.g., `diamond` -> `Items.DIAMOND`).
- **Silent Build Pipeline**: Invisibly manages a Gradle workspace to output a ready-to-use `.jar` file.

## 🛠️ Getting Started

### Prerequisites
- **Python 3.10+** (for the transpiler)
- **Java 17+ JDK** (for compiling the mod)
- An active internet connection (required for the initial Gradle dependency download)

### Your First Script (`hello.minethon`)
```python
when player joins:
    say "Welcome to Minethon!"
    give diamond 3
```

### Compiling
Currently, you can run the full pipeline via the test script:
```bash
python test_minethon.py
```

## 🤝 Contributing
We are in early alpha! Contributions are highly welcome. If you want to help build the future of accessible modding:

1. **Fork** the project.
2. Create your **Feature Branch** (`git checkout -b feature/AmazingFeature`).
3. **Commit** your changes (`git commit -m 'Add some AmazingFeature'`).
4. **Push** to the branch (`git push origin feature/AmazingFeature`).
5. Open a **Pull Request**.

## 🗺️ Roadmap
- [x] Level A: Lexer (v0.1)
- [x] Level B: Parser & AST (v0.1)
- [x] Level C: Semantic Validator (v0.1)
- [x] Level D: Registry System (v0.1)
- [x] Level E: Java Generator (v0.1)
- [x] Level F: Silent Build Pipeline (v0.1)
- [ ] **Upcoming**: Complex Expressions & Conditions (v0.2)
- [ ] **Upcoming**: Support for variables (`gold_count = 5`)
- [ ] **Upcoming**: CLI Tooling (`minethon build script.minethon`)

## 📄 License
Distributed under the MIT License. See `LICENSE` for more information.
