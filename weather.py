import tkinter as tk
from tkinter import ttk, messagebox
import tkinter.font as tkfont
from pathlib import Path
import requests
from datetime import datetime
import json
import os

# API endpoints
GEOCODING_API = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_API = "https://api.open-meteo.com/v1/forecast"

# Weather emoji mapping
WEATHER_EMOJI = {
    0: "☀️",      # Clear sky
    1: "🌤️",      # Mainly clear
    2: "⛅",      # Partly cloudy
    3: "☁️",      # Overcast
    45: "🌫️",     # Foggy           
    48: "🌫️",     # Depositing rime fog
    51: "🌦️",     # Light drizzle
    53: "🌧️",     # Moderate drizzle
    55: "🌧️",     # Dense drizzle
    61: "🌧️",     # Slight rain 
    63: "🌧️",     # Moderate rain
    65: "⛈️",     # Heavy rain
    71: "❄️",     # Slight snow
    73: "❄️",     # Moderate snow
    75: "❄️",     # Heavy snow
    77: "❄️",     # Snow grains
    80: "🌦️",     # Slight rain showers
    81: "🌧️",     # Moderate rain showers
    82: "⛈️",     # Violent rain showers
    85: "❄️",     # Slight snow showers
    86: "❄️",     # Heavy snow showers
    95: "⛈️",     # Thunderstorm
    96: "⛈️",     # Thunderstorm with slight hail
    99: "⛈️",     # Thunderstorm with heavy hail
}

WEATHER_DESCRIPTION = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Foggy",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}

FAVORITES_FILE = "favorite_cities.json"

# Visual theme
ACCENT = "#06b6d4"
BG = "#eef6fb"
CARD_BG = "#ffffff"
TEXT_COLOR = "#0f1724"
HOVER_BG = "#f1fbff"


class WeatherApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🌤️ Weather App")
        self.root.geometry("980x720")
        self.root.configure(bg=BG)
        
        self.temp_unit = tk.StringVar(value="fahrenheit")
        self.theme = tk.StringVar(value="light")
        self.favorites = self.load_favorites()
        self.current_city_info = None
        self.current_weather = None
        self.icon_cache: dict[int, tk.PhotoImage] = {}
        self.icons_dir = Path(__file__).parent / "icons"
        # ensure icons dir exists and try to generate sample icons
        try:
            self.icons_dir.mkdir(exist_ok=True)
            self.generate_sample_icons()
        except Exception:
            pass
        
        self.setup_styles()
        self.setup_ui()
    
    def load_favorites(self):
        """Load favorite cities from file."""
        if os.path.exists(FAVORITES_FILE):
            try:
                with open(FAVORITES_FILE, "r") as f:
                    return json.load(f)
            except:
                return []
        return []
    
    def save_favorites(self):
        """Save favorite cities to file."""
        with open(FAVORITES_FILE, "w") as f:
            json.dump(self.favorites, f)
    
    def setup_ui(self):
        """Set up the GUI layout."""
        # Header banner
        header = tk.Frame(self.root, bg=ACCENT, height=70)
        header.pack(fill="x", padx=0, pady=0)
        header.pack_propagate(False)
        title_font = tkfont.Font(family="Segoe UI", size=20, weight="bold")
        tk.Label(header, text="🌤️  Weather App", bg=ACCENT, fg="white", font=title_font).pack(side="left", padx=20)
        desc = tk.Label(header, text="Simple, fast, beautiful forecasts", bg=ACCENT, fg="white", font=("Segoe UI", 10))
        desc.pack(side="left", padx=10)
        
        # Search frame
        search_frame = tk.Frame(self.root, bg=BG, pady=10)
        search_frame.pack(fill="x", padx=12, pady=12)
        
        tk.Label(search_frame, text="City:", bg=BG, fg=TEXT_COLOR, font=("Segoe UI", 10)).pack(side="left", padx=6)
        self.city_entry = ttk.Entry(search_frame, width=36, font=("Segoe UI", 11))
        self.city_entry.pack(side="left", padx=6)
        self.city_entry.bind("<Return>", lambda e: self.search_weather())
        
        ttk.Button(search_frame, text="Search", command=self.search_weather, style="Accent.TButton").pack(side="left", padx=8)
        
        # Temperature unit selection
        ttk.Label(search_frame, text="Units:").pack(side="left", padx=20)
        ttk.Radiobutton(search_frame, text="°F (Fahrenheit)", variable=self.temp_unit, 
                       value="fahrenheit", command=self.refresh_display).pack(side="left", padx=5)
        ttk.Radiobutton(search_frame, text="°C (Celsius)", variable=self.temp_unit, 
                       value="celsius", command=self.refresh_display).pack(side="left", padx=5)
        
        # Theme toggle
        ttk.Label(search_frame, text="Theme:").pack(side="left", padx=12)
        ttk.Radiobutton(search_frame, text="Light", variable=self.theme, value="light", command=self.apply_theme).pack(side="left", padx=2)
        ttk.Radiobutton(search_frame, text="Dark", variable=self.theme, value="dark", command=self.apply_theme).pack(side="left", padx=2)
        
        # Favorites frame
        fav_frame = tk.Frame(self.root, bg=BG)
        fav_frame.pack(fill="x", padx=12, pady=6)
        ttk.Label(fav_frame, text="Favorite Cities:", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=6)
        self.fav_buttons_frame = tk.Frame(fav_frame, bg=BG)
        self.fav_buttons_frame.pack(fill="x", padx=4, pady=6)
        
        self.update_favorites_buttons()
        
        # Current weather frame (card)
        self.weather_frame = tk.Frame(self.root, bg=BG)
        self.weather_frame.pack(fill="both", expand=False, padx=12, pady=6)
        card = tk.Frame(self.weather_frame, bg=CARD_BG, relief="raised", bd=1)
        card.pack(fill="x", padx=6, pady=6)
        self.weather_icon_label = tk.Label(card, bg=CARD_BG)
        self.weather_icon_label.pack(side="left", padx=12, pady=12)
        self.weather_text_label = tk.Label(card, text="Enter a city name to see weather", bg=CARD_BG, fg=TEXT_COLOR, 
                           font=("Segoe UI", 12), justify="left", anchor="w")
        self.weather_text_label.pack(fill="x", padx=(0,12))
        
        # Forecast frame
        self.forecast_frame = tk.Frame(self.root, bg=BG)
        self.forecast_frame.pack(fill="both", expand=True, padx=12, pady=6)
        ttk.Label(self.forecast_frame, text="5-Day Forecast", font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=6)
        self.forecast_canvas = tk.Canvas(self.forecast_frame, bg=BG, height=160, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.forecast_frame, orient="horizontal", command=self.forecast_canvas.xview)
        self.forecast_scrollable = tk.Frame(self.forecast_canvas, bg=BG)
        
        self.forecast_scrollable.bind(
            "<Configure>",
            lambda e: self.forecast_canvas.configure(scrollregion=self.forecast_canvas.bbox("all"))
        )
        
        self.forecast_canvas.create_window((0, 0), window=self.forecast_scrollable, anchor="nw")
        self.forecast_canvas.configure(xscrollcommand=scrollbar.set)
        
        self.forecast_canvas.pack(fill="both", expand=True)
        scrollbar.pack(fill="x", padx=6, pady=6)

    def setup_styles(self):
        """Configure ttk styles and fonts for a modern look."""
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TLabel", background=BG, foreground=TEXT_COLOR, font=("Segoe UI", 10))
        style.configure("TButton", font=("Segoe UI", 10))
        style.configure("Accent.TButton", background=ACCENT, foreground="white")
        style.map("Accent.TButton", background=[("active", "#096cd6")])
        style.configure("Card.TFrame", background=CARD_BG)

    def apply_theme(self):
        """Apply light or dark theme."""
        if self.theme.get() == "dark":
            self.root.configure(bg="#0f1724")
            self.weather_text_label.config(bg="#0b1220", fg="#e6eef8")
            self.weather_icon_label.config(bg="#0b1220")
        else:
            self.root.configure(bg=BG)
            self.weather_text_label.config(bg=CARD_BG, fg=TEXT_COLOR)
            self.weather_icon_label.config(bg=CARD_BG)

    def get_icon_for_code(self, code: int):
        """Return a PhotoImage for the weather code if a PNG exists in ./icons/{code}.png."""
        try:
            if code in self.icon_cache:
                return self.icon_cache[code]
            path = self.icons_dir / f"{code}.png"
            if path.exists():
                img = tk.PhotoImage(file=str(path))
                self.icon_cache[code] = img
                return img
        except Exception:
            pass
        return None

    def generate_sample_icons(self):
        """Try to create simple PNG icons using Pillow for a few weather codes.
        If Pillow is not installed, this is a no-op and the app will use emojis.
        """
        try:
            from PIL import Image, ImageDraw
        except Exception:
            return

        size = (64, 64)
        samples = {
            0: ("sun", (255, 214, 10)),
            61: ("rain", (30, 144, 255)),
            71: ("snow", (240, 240, 240)),
            95: ("storm", (255, 215, 0)),
        }

        for code, (kind, color) in samples.items():
            path = self.icons_dir / f"{code}.png"
            if path.exists():
                continue
            img = Image.new("RGBA", size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            if kind == "sun":
                # draw sun circle
                draw.ellipse((8, 8, 56, 56), fill=color)
            elif kind == "rain":
                draw.rectangle((8, 8, 56, 36), fill=(200, 200, 200))
                # raindrops
                for x in (20, 32, 44):
                    draw.ellipse((x, 36, x+6, 46), fill=color)
            elif kind == "snow":
                draw.rectangle((8, 8, 56, 36), fill=(200, 200, 200))
                draw.text((20, 36), "❄", fill=color)
            elif kind == "storm":
                draw.rectangle((8, 8, 56, 36), fill=(120, 120, 140))
                draw.polygon([(34,20),(28,36),(38,36),(30,52)], fill=color)
            try:
                img.save(path)
            except Exception:
                pass

    def start_header_animation(self):
        """Start a subtle moving cloud animation in the header."""
        # create a small canvas overlay in header
        try:
            header_canvas = tk.Canvas(self.root, bg=ACCENT, height=70, width=200, highlightthickness=0)
            header_canvas.place(x=750, y=0)
            cloud = header_canvas.create_text(-30, 30, text="☁️", font=("Segoe UI", 28))
            def animate():
                header_canvas.move(cloud, 2, 0)
                x = header_canvas.coords(cloud)[0]
                if x > 250:
                    header_canvas.coords(cloud, -30, 30)
                header_canvas.after(80, animate)
            animate()
        except Exception:
            pass
    
    def update_favorites_buttons(self):
        """Update favorite city buttons."""
        for widget in self.fav_buttons_frame.winfo_children():
            widget.destroy()
        
        if not self.favorites:
            ttk.Label(self.fav_buttons_frame, text="No favorites yet").pack(side="left", padx=5)
            return
        
        for city in self.favorites:
            btn_frame = ttk.Frame(self.fav_buttons_frame)
            btn_frame.pack(side="left", padx=5)
            
            ttk.Button(btn_frame, text=city, 
                      command=lambda c=city: self.search_weather(c)).pack(side="left", padx=2)
            ttk.Button(btn_frame, text="✕", width=2,
                      command=lambda c=city: self.remove_favorite(c)).pack(side="left", padx=2)
    
    def search_weather(self, city=None):
        """Search for weather in a city."""
        if city is None:
            city = self.city_entry.get().strip()
        
        if not city:
            messagebox.showwarning("Input Error", "Please enter a city name")
            return
        
        try:
            # Get coordinates
            response = requests.get(GEOCODING_API, params={"name": city, "count": 1})
            response.raise_for_status()
            data = response.json()
            
            if not data.get("results"):
                messagebox.showerror("Not Found", f"City '{city}' not found")
                return
            
            result = data["results"][0]
            self.current_city_info = {
                "latitude": result["latitude"],
                "longitude": result["longitude"],
                "name": result["name"],
                "country": result.get("country", ""),
            }
            
            # Get weather data (including 5-day forecast)
            params = {
                "latitude": self.current_city_info["latitude"],
                "longitude": self.current_city_info["longitude"],
                "current": "temperature_2m,weather_code,wind_speed_10m,relative_humidity_2m",
                "daily": "weather_code,temperature_2m_max,temperature_2m_min",
                "temperature_unit": self.temp_unit.get(),
            }
            
            response = requests.get(WEATHER_API, params=params)
            response.raise_for_status()
            self.current_weather = response.json()
            
            self.city_entry.delete(0, tk.END)
            self.refresh_display()
            
            # Add to favorites if not already there
            if self.current_city_info["name"] not in self.favorites:
                self.favorites.append(self.current_city_info["name"])
                self.save_favorites()
                self.update_favorites_buttons()
        
        except requests.exceptions.RequestException as e:
            messagebox.showerror("Error", f"Error fetching weather data: {e}")
    
    def remove_favorite(self, city):
        """Remove a city from favorites."""
        self.favorites.remove(city)
        self.save_favorites()
        self.update_favorites_buttons()
    
    def refresh_display(self):
        """Refresh the weather display."""
        if not self.current_weather or not self.current_city_info:
            return
        
        self.display_current_weather()
        self.display_forecast()
    
    def display_current_weather(self):
        """Display current weather information."""
        current = self.current_weather["current"] # type: ignore
        unit = "°F" if self.temp_unit.get() == "fahrenheit" else "°C"

        weather_code = current["weather_code"]
        description = WEATHER_DESCRIPTION.get(weather_code, "Unknown")

        # Icon (PNG) if available, otherwise emoji
        icon = self.get_icon_for_code(weather_code)
        if icon:
            self.weather_icon_label.config(image=icon)
            self.weather_icon_label.image = icon # type: ignore
            icon_text = ""
        else:
            emoji = WEATHER_EMOJI.get(weather_code, "❓")
            self.weather_icon_label.config(text=emoji, font=("Segoe UI", 28), fg=ACCENT)
            icon_text = emoji

        weather_text = f"{self.current_city_info['name']}, {self.current_city_info['country']}\n\n"
        weather_text += f"Temperature: {current['temperature_2m']}{unit}\n"
        weather_text += f"Condition: {description}\n"
        weather_text += f"Humidity: {current['relative_humidity_2m']}%\n"
        weather_text += f"Wind Speed: {current['wind_speed_10m']} mph\n"
        weather_text += f"Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

        self.weather_text_label.config(text=weather_text)
    
    def display_forecast(self):
        """Display 5-day forecast."""
        for widget in self.forecast_scrollable.winfo_children():
            widget.destroy()
        
        daily = self.current_weather["daily"] # type: ignore
        unit = "°F" if self.temp_unit.get() == "fahrenheit" else "°C"
        
        for i in range(min(5, len(daily["time"]))):
            date = daily["time"][i]
            weather_code = daily["weather_code"][i]
            temp_max = daily["temperature_2m_max"][i]
            temp_min = daily["temperature_2m_min"][i]
            
            description = WEATHER_DESCRIPTION.get(weather_code, "Unknown")

            day_frame = tk.Frame(self.forecast_scrollable, bg=CARD_BG, relief="raised", bd=1)
            day_frame.pack(side="left", padx=10, pady=5)
            # hover highlight
            def on_enter(e, w=day_frame):
                w.config(bg="#eef6ff")
            def on_leave(e, w=day_frame):
                w.config(bg=CARD_BG)
            day_frame.bind("<Enter>", on_enter)
            day_frame.bind("<Leave>", on_leave)
            # icon for forecast
            icon = self.get_icon_for_code(weather_code)
            if icon:
                lbl_icon = tk.Label(day_frame, image=icon, bg=CARD_BG)
                lbl_icon.image = icon # type: ignore
                lbl_icon.pack(padx=8, pady=6)
            else:
                lbl_icon = tk.Label(day_frame, text=WEATHER_EMOJI.get(weather_code, "❓"), font=("Segoe UI", 20), bg=CARD_BG)
                lbl_icon.pack(padx=8, pady=6)

            tk.Label(day_frame, text=date, font=("Segoe UI", 10, "bold"), bg=CARD_BG).pack()
            tk.Label(day_frame, text=description, font=("Segoe UI", 9), bg=CARD_BG).pack()
            tk.Label(day_frame, text=f"High: {temp_max}{unit}", font=("Segoe UI", 9), bg=CARD_BG).pack()
            tk.Label(day_frame, text=f"Low: {temp_min}{unit}", font=("Segoe UI", 9), bg=CARD_BG).pack()

def main():
    root = tk.Tk()
    app = WeatherApp(root)
    # apply initial theme and start animations
    app.apply_theme()
    app.start_header_animation()
    root.mainloop()


if __name__ == "__main__":
    main()
    