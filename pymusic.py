import tkinter as tk
from tkinter import ttk
import threading
import time
import math
import numpy as np
import traceback

# --- Audio backend selection: prefer sounddevice, fallback to simpleaudio ---
# We'll try to use sounddevice (which can play numpy arrays directly). If it's
# not available, fall back to simpleaudio. If neither is available, the GUI
# will run but audio playback will be skipped.
AUDIO_BACKEND = None
sa = None
sd = None
try:
    import sounddevice as sd
    AUDIO_BACKEND = 'sounddevice'
    print("Audio backend: sounddevice")
except Exception:
    try:
        import simpleaudio as sa
        AUDIO_BACKEND = 'simpleaudio'
        # simpleaudio can crash on some systems when used from threads or
        # with certain audio drivers. Disable it by default here to avoid
        # native crashes; prefer installing 'sounddevice' instead.
        print("Audio backend: simpleaudio (detected) — disabling due to stability concerns; install 'sounddevice' for audio)")
        # Disable simpleaudio usage
        AUDIO_BACKEND = None
        sa = None
    except Exception:
        AUDIO_BACKEND = None
        print("Warning: No audio backend available. Install 'sounddevice' or 'simpleaudio' for audio playback.")

# --- Audio Constants ---
SAMPLE_RATE = 44100  # 44.1kHz is standard CD quality
BIT_DEPTH = 2        # 16-bit audio (2 bytes per sample)

# --- Musical Scales (A simple selection for improvisation) ---
SCALES = {
    "Major": [0, 2, 4, 5, 7, 9, 11],       # W-W-H-W-W-W-H
    "Minor": [0, 2, 3, 5, 7, 8, 10],      # W-H-W-W-H-W-W
    "Pentatonic": [0, 3, 5, 7, 10],       # Simple, soulful
    "Chromatic": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11] # All notes
}

# --- Core Music Logic ---
class MusicGenerator:
    """Handles the creation and playback of the improvised music."""
    def __init__(self, root, get_params_func):
        self.root = root
        self.get_params = get_params_func
        self._playing = threading.Event()
        self._thread = None
        self.note_player = None

    def start(self):
        """Starts the music generation thread."""
        if not self._thread or not self._thread.is_alive():
            # Print a stack trace to see who invoked start() for debugging
            print("Music generator starting; call stack:")
            traceback.print_stack(limit=6)
            self._playing.set()
            self._thread = threading.Thread(target=self._run, daemon=True)
            self._thread.start()
            print("Music generator started.")

    def stop(self):
        """Stops the music generation thread."""
        self._playing.clear()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0) # Wait for thread to finish
            print("Music generator stopped.")

    def _generate_sine_wave(self, frequency, duration):
        """Generates a 16-bit sine wave numpy array."""
        t = np.linspace(0, duration, int(SAMPLE_RATE * duration), False)
        # Generate the wave (440 Hz is A4)
        audio = np.sin(frequency * t * 2 * np.pi)

        # Apply a simple amplitude envelope (Attack-Decay)
        attack_duration = 0.01  # Short attack
        decay_duration = 0.05   # Short decay

        # Create a linear attack segment
        attack_samples = int(attack_duration * SAMPLE_RATE)
        attack_env = np.linspace(0, 1.0, max(attack_samples, 1))

        # Create a linear decay segment (from 1.0 down to 0)
        decay_samples = int(decay_duration * SAMPLE_RATE)
        decay_env = np.linspace(1.0, 0, max(decay_samples, 1))

        # Total length of the audio buffer
        total_samples = len(audio)

        # Combine envelopes: Attack, then sustain/decay, then silent padding
        env = np.ones(total_samples)
        if total_samples > 0:
            # Apply attack
            if attack_samples > 0:
                env[:min(attack_samples, total_samples)] = attack_env[:min(attack_samples, total_samples)]

            # Apply decay
            if decay_samples > 0 and total_samples > decay_samples:
                env[total_samples - decay_samples:] = decay_env[:min(decay_samples, total_samples)]

            audio = audio * env * 0.5  # Apply envelope and overall volume reduction

        # Convert to 16-bit integers and return the numpy array. We'll convert
        # to bytes only if the backend requires it (simpleaudio).
        audio *= 32767  # Max amplitude for 16-bit (2^15 - 1)
        audio = audio.astype(np.int16)
        return audio

    def _get_frequency(self, midi_note):
        """Converts a MIDI note number (e.g., 60 for C4) to frequency (Hz)."""
        # Frequency = 440 * 2^((midi_note - 69) / 12)
        return 440.0 * (2.0 ** ((midi_note - 69) / 12.0))

    def _run(self):
        """The main music loop for improvisation."""
        while self._playing.is_set():
            # 1. Get current parameters from GUI
            params = self.get_params()
            bpm = params['bpm']
            density = params['density']
            selected_scale_name = params['scale']
            selected_scale = SCALES.get(selected_scale_name, SCALES["Major"])
            
            # Calculate note duration based on BPM (e.g., a quarter note)
            # 60 seconds / BPM = time for one beat
            base_duration = 60.0 / bpm
            
            # Calculate the time to wait between notes (adjusted by density)
            # Density acts as a multiplier: lower density -> longer wait
            wait_time = base_duration / (density / 100.0)
            note_duration = base_duration * 0.8 # Note is slightly shorter than the beat

            # 2. Improvisation logic
            
            # Choose a random root pitch (e.g., C3 = MIDI 48, C4 = MIDI 60)
            # Let's start the octave around C4 (MIDI 60)
            base_midi = 60 + int(np.random.choice([0, 12, -12])) 
            
            # Pick a random degree from the selected scale
            degree = np.random.choice(selected_scale)
            
            midi_note = base_midi + degree
            
            # 3. Generate and Play
            frequency = self._get_frequency(midi_note)
            
            # Generate audio array (numpy int16)
            audio_array = self._generate_sine_wave(frequency, note_duration)
            try:
                if AUDIO_BACKEND == 'sounddevice' and sd is not None:
                    # sounddevice accepts float32 arrays in range [-1.0, 1.0]
                    # Schedule playback on the Tk main thread to avoid native threading issues
                    def _sd_play():
                        try:
                            sd.play(audio_array.astype(np.float32) / 32767.0, samplerate=SAMPLE_RATE)
                        except Exception as _e:
                            print(f"sounddevice playback error: {_e}")
                    try:
                        self.root.after(0, _sd_play)
                    except Exception:
                        # If scheduling fails, try direct call as a last resort
                        _sd_play()
                elif AUDIO_BACKEND == 'simpleaudio' and sa is not None:
                    # simpleaudio expects raw bytes; schedule play_buffer on main thread
                    def _sa_play():
                        try:
                            sa.play_buffer(
                                audio_array.tobytes(),     # Audio data bytes
                                num_channels=1,            # Mono
                                bytes_per_sample=BIT_DEPTH,# 16-bit
                                sample_rate=SAMPLE_RATE    # 44100 Hz
                            )
                        except Exception as _e:
                            print(f"simpleaudio playback error: {_e}")
                    try:
                        self.root.after(0, _sa_play)
                    except Exception:
                        _sa_play()
                else:
                    # No audio backend available; skip playback
                    # Sleep for the note duration (so timing remains consistent)
                    time.sleep(note_duration)
            except Exception as e:
                print(f"Error during audio playback: {e}")
                self._playing.clear() # Stop if there is a critical error
                break

            # 4. Wait for the next note
            time.sleep(wait_time)

# --- GUI Application ---
class Application(tk.Frame):
    def __init__(self, master=None):
        super().__init__(master)
        self.master = master
        self.master.title("Algorithmic Music Improviser")
        self.music_generator = MusicGenerator(master, self.get_current_params)
        self.pack(padx=20, pady=20, fill="both", expand=True)
        self.create_widgets()

    def create_widgets(self):
        # Configure style for a modern look
        s = ttk.Style()
        s.theme_use('clam')
        s.configure("TFrame", background="#282c34")
        s.configure("TLabel", background="#282c34", foreground="#ffffff", font=('Helvetica', 12))
        s.configure("TButton", font=('Helvetica', 12, 'bold'), padding=10)
        # Use the built-in horizontal scale style so ttk can find the correct layout
        s.configure("Horizontal.TScale", background="#282c34", troughcolor="#3e4451")

        # Main frame
        main_frame = ttk.Frame(self, padding="20 20 20 20", style="TFrame")
        main_frame.pack(fill="both", expand=True)

        # Title
        title_label = ttk.Label(main_frame, text="Gemini Music Improviser", 
                                font=('Helvetica', 18, 'bold'), anchor='center', style="TLabel")
        title_label.pack(pady=(0, 25))

        # --- Sliders Frame ---
        sliders_frame = ttk.Frame(main_frame, style="TFrame")
        sliders_frame.pack(pady=10, fill='x')

        # 1. Tempo (BPM) Control
        ttk.Label(sliders_frame, text="Tempo (BPM): 60 - 180", style="TLabel").grid(row=0, column=0, padx=10, pady=5, sticky='w')
        self.bpm_scale = ttk.Scale(sliders_frame, from_=60, to=180, orient=tk.HORIZONTAL, length=300, style="Horizontal.TScale")
        self.bpm_scale.set(120)
        self.bpm_scale.grid(row=0, column=1, padx=10, pady=5, sticky='ew')
        
        # 2. Density (Note frequency) Control
        ttk.Label(sliders_frame, text="Density (Note Rate): 10 - 200%", style="TLabel").grid(row=1, column=0, padx=10, pady=5, sticky='w')
        self.density_scale = ttk.Scale(sliders_frame, from_=10, to=200, orient=tk.HORIZONTAL, length=300, style="Horizontal.TScale")
        self.density_scale.set(100)
        self.density_scale.grid(row=1, column=1, padx=10, pady=5, sticky='ew')

        sliders_frame.grid_columnconfigure(1, weight=1)

        # --- Scale Selection ---
        ttk.Label(main_frame, text="Musical Scale:", style="TLabel").pack(pady=(20, 5))
        self.scale_var = tk.StringVar(self.master)
        self.scale_var.set("Major")  # Default value
        
        scale_options = list(SCALES.keys())
        self.scale_menu = ttk.Combobox(main_frame, textvariable=self.scale_var, values=scale_options, 
                                       state="readonly", font=('Helvetica', 11), width=15)
        self.scale_menu.pack(pady=10)

        # --- Control Buttons ---
        buttons_frame = ttk.Frame(main_frame, style="TFrame")
        buttons_frame.pack(pady=30)

        self.start_button = ttk.Button(buttons_frame, text="START MUSIC", command=self.start_music, style="TButton")
        self.start_button.grid(row=0, column=0, padx=15, ipadx=10, ipady=5)

        self.stop_button = ttk.Button(buttons_frame, text="STOP MUSIC", command=self.stop_music, state=tk.DISABLED, style="TButton")
        self.stop_button.grid(row=0, column=1, padx=15, ipadx=10, ipady=5)
        
        # Instructions/Status
        self.status_label = ttk.Label(main_frame, text="Ready. Adjust parameters and press START.", 
                                      font=('Helvetica', 10, 'italic'), foreground="#61afef", style="TLabel")
        self.status_label.pack(pady=10)

    def get_current_params(self):
        """Retrieves all current settings from the GUI elements."""
        try:
            bpm = self.bpm_scale.get()
        except:
            bpm = 120
            
        try:
            density = self.density_scale.get()
        except:
            density = 100

        return {
            'bpm': bpm,
            'density': density,
            'scale': self.scale_var.get()
        }

    def start_music(self):
        """Callback to start the generator."""
        self.music_generator.start()
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        self.status_label.config(text=f"Playing! Scale: {self.scale_var.get()} | BPM: {int(self.bpm_scale.get())}")

    def stop_music(self):
        """Callback to stop the generator."""
        self.music_generator.stop()
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.status_label.config(text="Stopped. Ready to improvise again.")

# --- Main Execution ---
if __name__ == "__main__":
    try:
        root = tk.Tk()
        app = Application(master=root)
        
        # Handle window closing to ensure the thread is cleaned up
        def on_closing():
            app.music_generator.stop()
            root.destroy()
            
        root.protocol("WM_DELETE_WINDOW", on_closing)
        root.mainloop()

    except Exception as e:
        print(f"An unexpected error occurred in the main application: {e}")
