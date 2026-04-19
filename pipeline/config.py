"""
Configuration for the ElectroLearn agent pipeline.
"""

import os
from pathlib import Path

# ── Paths ──────────────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_RESOURCES_DIR = DATA_DIR / "raw_resources"
CURATED_DIR = DATA_DIR / "curated"
COURSES_DIR = DATA_DIR / "courses"

# ── Claude API ─────────────────────────────────────────────────────────────────
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = "claude-sonnet-4-6"
MAX_TOKENS = 4096

# ── Search settings ────────────────────────────────────────────────────────────
MAX_SEARCH_RESULTS = 10
SEARCH_PAUSE_SECONDS = 1.5  # Pause between searches to avoid rate limits

# ── Subjects and topics ───────────────────────────────────────────────────────
SUBJECTS = {
    "basic_circuits": {
        "name": "Basic Circuits",
        "description": "Fundamental circuit theory for working professionals",
        "difficulty": "beginner",
        "topics": [
            "Voltage, current, and resistance fundamentals",
            "Ohm's Law and power calculations",
            "Series and parallel circuits",
            "Kirchhoff's voltage and current laws",
            "Capacitors and capacitance",
            "Inductors and inductance",
            "RC, RL, and RLC circuits",
            "AC vs DC circuits",
            "Impedance and reactance",
            "Circuit analysis techniques (mesh and nodal analysis)",
            "Thevenin and Norton equivalent circuits",
            "Circuit simulation tools and practical lab skills",
        ],
    },
    "analog_electronics": {
        "name": "Analog Electronics",
        "description": "Analog circuit design and analysis",
        "difficulty": "intermediate",
        "topics": [
            "Diodes and rectifier circuits",
            "Bipolar junction transistors (BJT)",
            "Field-effect transistors (MOSFET, JFET)",
            "Transistor biasing and amplifier configurations",
            "Operational amplifiers (op-amps) fundamentals",
            "Op-amp circuits: inverting, non-inverting, summing, differential",
            "Active filters (low-pass, high-pass, band-pass)",
            "Oscillators and waveform generators",
            "Voltage regulators and linear power supplies",
            "Analog-to-digital and digital-to-analog conversion",
        ],
    },
    "digital_electronics": {
        "name": "Digital Electronics",
        "description": "Digital logic design and microcontrollers",
        "difficulty": "intermediate",
        "topics": [
            "Number systems and binary arithmetic",
            "Logic gates and Boolean algebra",
            "Combinational logic circuits (multiplexers, decoders, adders)",
            "Sequential logic (flip-flops, counters, registers)",
            "Memory types (SRAM, DRAM, Flash, EEPROM)",
            "Introduction to microcontrollers (Arduino)",
            "Microcontroller programming basics",
            "Communication protocols (UART, SPI, I2C)",
            "Introduction to FPGA concepts",
            "Digital signal processing basics",
        ],
    },
    "pcb_design": {
        "name": "PCB Design",
        "description": "Printed circuit board design and manufacturing",
        "difficulty": "intermediate",
        "topics": [
            "PCB design fundamentals and terminology",
            "Schematic capture basics",
            "Component footprints and land patterns",
            "PCB layout guidelines and best practices",
            "Routing techniques (single-layer, multi-layer)",
            "Design rule checks (DRC) and design for manufacturing (DFM)",
            "Power and ground plane design",
            "Signal integrity basics",
            "PCB manufacturing process",
            "Introduction to KiCad (free EDA tool)",
        ],
    },
    "rf_wireless": {
        "name": "RF & Wireless Communications",
        "description": "Radio frequency and wireless communication fundamentals",
        "difficulty": "advanced",
        "topics": [
            "Electromagnetic wave fundamentals",
            "Transmission lines and characteristic impedance",
            "Antenna fundamentals and types",
            "RF signal modulation (AM, FM, digital modulation)",
            "Wireless communication standards (Wi-Fi, Bluetooth, Zigbee)",
            "Cellular network basics (4G LTE, 5G)",
            "RF filter and amplifier design",
            "Smith chart and impedance matching",
            "Link budget and propagation",
            "Software-defined radio (SDR) introduction",
        ],
    },
    "power_electronics": {
        "name": "Power Electronics",
        "description": "Power conversion and management circuits",
        "difficulty": "advanced",
        "topics": [
            "Power semiconductor devices (MOSFETs, IGBTs, thyristors)",
            "Buck converter (step-down)",
            "Boost converter (step-up)",
            "Buck-boost and flyback converters",
            "Full-bridge and half-bridge inverters",
            "Pulse-width modulation (PWM) techniques",
            "Power factor correction (PFC)",
            "Thermal management and heat sinking",
            "Battery charging circuits and battery management systems",
            "Solar inverters and renewable energy power electronics",
        ],
    },
}
