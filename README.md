<div align="center">

# 🤖 Robot Vacuum — Intelligent Agent Simulation

**Tkinter simulation of a vacuum-cleaner agent on a 2–25 room grid: simple-reflex, model-based and goal-based (BFS) agents.**

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white) ![Tkinter](https://img.shields.io/badge/Tkinter-2F6DB5?style=for-the-badge) ![Intro to AI](https://img.shields.io/badge/Intro%20to%20AI-8250df?style=for-the-badge) ![2026](https://img.shields.io/badge/2026-2ea44f?style=for-the-badge)

</div>

---

## 📖 Overview

A graphical simulation of the classic vacuum-cleaner world from *Artificial Intelligence: A Modern Approach*, generalised from two rooms to any grid of 2–25 rooms. The robot perceives its current room, decides between **Clean / Left / Right / Up / Down**, and three agent designs can be compared side by side: a simple reflex agent, a model-based agent that remembers how long ago each room was seen, and a goal-based agent that plans a BFS path to the nearest dirty room.

## ✨ Features

- Three agent types: simple reflex, model-based (with staleness memory) and goal-based (BFS)
- Room count chosen by the user (2–25); the best rows × columns layout is computed automatically
- Rooms get dirty again at a configurable interval; adjustable agent step speed
- Start / pause / stop controls and a live percept → action log
- Save the log as a .txt file

## 🚀 Getting Started

```bash
python robot_vacuum.py
```

## 📁 Project Structure

```text
ai-robot-vacuum-agent/
└── robot_vacuum.py
```

## 🎓 Context

Project 1 — Introduction to Artificial Intelligence, Fatih Sultan Mehmet Vakıf University, October 2026.

---

<div align="center">

Made by **[Yunus Emre Coşkun](https://github.com/yunusemrecskn)** · Computer Engineering @ Fatih Sultan Mehmet Vakıf University

</div>
