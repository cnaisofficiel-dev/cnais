#!/usr/bin/env python3
"""
API Backend pour le suivi des analytics No Code AI School
Collecte et traite les données de tracking en temps réel
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import sqlite3
import datetime
import os
from typing import Dict, List, Any
import threading
import time

app = Flask(__name__)
CORS(app)

# Configuration
DATABASE_PATH = '/home/ubuntu/cnais/data/analytics.db'
REAL_TIME_DATA = {}
REAL_TIME_LOCK = threading.Lock()

class AnalyticsAPI:
    def __init__(self):
        self.init_database()
        self.start_real_time_processor()
    
    def init_database(self):
        """Initialise la base de données SQLite"""
        os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
        
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        # Table des pages vues
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS page_views (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                page TEXT,
                timestamp INTEGER,
                referrer TEXT,
                user_agent TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Table des événements
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                event_name TEXT,
                properties TEXT,
                timestamp INTEGER,
                page TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Table des conversions
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS conversions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                conversion_type TEXT,
                value REAL,
                currency TEXT,
                timestamp INTEGER,
                page TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Table des données temps réel
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS realtime_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                current_page TEXT,
                is_active BOOLEAN,
                scroll_position INTEGER,
                viewport_width INTEGER,
                viewport_height INTEGER,
                timestamp INTEGER,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def start_real_time_processor(self):
        """Démarre le processeur de données temps réel"""
        def process_real_time():
            while True:
                with REAL_TIME_LOCK:
                    # Nettoyer les données anciennes (> 5 minutes)
                    current_time = int(time.time() * 1000)
                    expired_sessions = []
                    
                    for session_id, data in REAL_TIME_DATA.items():
                        if current_time - data.get('timestamp', 0) > 300000:  # 5 minutes
                            expired_sessions.append(session_id)
                    
                    for session_id in expired_sessions:
                        del REAL_TIME_DATA[session_id]
                
                time.sleep(30)  # Nettoyer toutes les 30 secondes
        
        thread = threading.Thread(target=process_real_time, daemon=True)
        thread.start()
    
    def save_page_view(self, data: Dict[str, Any]):
        """Sauvegarde une vue de page"""
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO page_views (session_id, page, timestamp, referrer, user_agent)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            data.get('sessionId'),
            data.get('page'),
            data.get('timestamp'),
            data.get('referrer'),
            data.get('userAgent')
        ))
        
        conn.commit()
        conn.close()
    
    def save_event(self, data: Dict[str, Any]):
        """Sauvegarde un événement"""
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        properties = data.get('properties', {})
        
        cursor.execute('''
            INSERT INTO events (session_id, event_name, properties, timestamp, page)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            properties.get('sessionId'),
            data.get('name'),
            json.dumps(properties),
            properties.get('timestamp'),
            properties.get('page')
        ))
        
        conn.commit()
        conn.close()
    
    def save_conversion(self, data: Dict[str, Any]):
        """Sauvegarde une conversion"""
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO conversions (session_id, conversion_type, value, currency, timestamp, page)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            data.get('sessionId'),
            data.get('type'),
            data.get('value', 0),
            data.get('currency', 'EUR'),
            data.get('timestamp'),
            data.get('page')
        ))
        
        conn.commit()
        conn.close()
    
    def save_realtime_data(self, data: Dict[str, Any]):
        """Sauvegarde les données temps réel"""
        with REAL_TIME_LOCK:
            REAL_TIME_DATA[data.get('sessionId')] = data
        
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        viewport = data.get('viewportSize', {})
        
        cursor.execute('''
            INSERT INTO realtime_data (session_id, current_page, is_active, scroll_position, 
                                     viewport_width, viewport_height, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            data.get('sessionId'),
            data.get('currentPage'),
            data.get('isActive', False),
            data.get('scrollPosition', 0),
            viewport.get('width', 0),
            viewport.get('height', 0),
            data.get('timestamp')
        ))
        
        conn.commit()
        conn.close()
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Récupère les données pour le dashboard"""
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        # Statistiques générales (dernières 24h)
        yesterday = int((datetime.datetime.now() - datetime.timedelta(days=1)).timestamp() * 1000)
        
        # Visiteurs uniques
        cursor.execute('''
            SELECT COUNT(DISTINCT session_id) FROM page_views 
            WHERE timestamp > ?
        ''', (yesterday,))
        unique_visitors = cursor.fetchone()[0]
        
        # Pages vues
        cursor.execute('''
            SELECT COUNT(*) FROM page_views 
            WHERE timestamp > ?
        ''', (yesterday,))
        page_views = cursor.fetchone()[0]
        
        # Conversions
        cursor.execute('''
            SELECT COUNT(*), SUM(value) FROM conversions 
            WHERE timestamp > ?
        ''', (yesterday,))
        conversion_data = cursor.fetchone()
        conversions = conversion_data[0] or 0
        revenue = conversion_data[1] or 0
        
        # Taux de conversion
        conversion_rate = (conversions / unique_visitors * 100) if unique_visitors > 0 else 0
        
        # Événements populaires
        cursor.execute('''
            SELECT event_name, COUNT(*) as count FROM events 
            WHERE timestamp > ? 
            GROUP BY event_name 
            ORDER BY count DESC 
            LIMIT 10
        ''', (yesterday,))
        popular_events = cursor.fetchall()
        
        # Pages populaires
        cursor.execute('''
            SELECT page, COUNT(*) as count FROM page_views 
            WHERE timestamp > ? 
            GROUP BY page 
            ORDER BY count DESC 
            LIMIT 10
        ''', (yesterday,))
        popular_pages = cursor.fetchall()
        
        # Données temps réel
        with REAL_TIME_LOCK:
            active_sessions = len(REAL_TIME_DATA)
            current_pages = {}
            for session_data in REAL_TIME_DATA.values():
                page = session_data.get('currentPage', 'unknown')
                current_pages[page] = current_pages.get(page, 0) + 1
        
        conn.close()
        
        return {
            'summary': {
                'unique_visitors': unique_visitors,
                'page_views': page_views,
                'conversions': conversions,
                'revenue': revenue,
                'conversion_rate': round(conversion_rate, 2),
                'active_sessions': active_sessions
            },
            'popular_events': [{'name': name, 'count': count} for name, count in popular_events],
            'popular_pages': [{'page': page, 'count': count} for page, count in popular_pages],
            'realtime': {
                'active_sessions': active_sessions,
                'current_pages': current_pages
            }
        }
    
    def get_traffic_data(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Récupère les données de trafic par heure"""
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        start_time = int((datetime.datetime.now() - datetime.timedelta(hours=hours)).timestamp() * 1000)
        
        cursor.execute('''
            SELECT 
                strftime('%H', datetime(timestamp/1000, 'unixepoch')) as hour,
                COUNT(DISTINCT session_id) as visitors,
                COUNT(*) as page_views
            FROM page_views 
            WHERE timestamp > ?
            GROUP BY hour
            ORDER BY hour
        ''', (start_time,))
        
        traffic_data = cursor.fetchall()
        conn.close()
        
        return [
            {
                'hour': f"{hour}:00",
                'visitors': visitors,
                'page_views': page_views
            }
            for hour, visitors, page_views in traffic_data
        ]

# Instance globale
analytics_api = AnalyticsAPI()

@app.route('/api/analytics', methods=['POST'])
def receive_analytics():
    """Endpoint pour recevoir les données d'analytics"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        data_type = data.get('type')
        payload = data.get('data', {})
        
        if data_type == 'pageview':
            analytics_api.save_page_view(payload)
        elif data_type == 'event':
            analytics_api.save_event(payload)
        elif data_type == 'conversion':
            analytics_api.save_conversion(payload)
        elif data_type == 'realtime':
            analytics_api.save_realtime_data(payload)
        else:
            return jsonify({'error': f'Unknown data type: {data_type}'}), 400
        
        return jsonify({'status': 'success'}), 200
        
    except Exception as e:
        print(f"Erreur lors du traitement des analytics: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/dashboard', methods=['GET'])
def get_dashboard():
    """Endpoint pour récupérer les données du dashboard"""
    try:
        dashboard_data = analytics_api.get_dashboard_data()
        return jsonify(dashboard_data), 200
    except Exception as e:
        print(f"Erreur lors de la récupération du dashboard: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/traffic', methods=['GET'])
def get_traffic():
    """Endpoint pour récupérer les données de trafic"""
    try:
        hours = request.args.get('hours', 24, type=int)
        traffic_data = analytics_api.get_traffic_data(hours)
        return jsonify(traffic_data), 200
    except Exception as e:
        print(f"Erreur lors de la récupération du trafic: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/api/realtime', methods=['GET'])
def get_realtime():
    """Endpoint pour récupérer les données temps réel"""
    try:
        with REAL_TIME_LOCK:
            realtime_data = {
                'active_sessions': len(REAL_TIME_DATA),
                'sessions': list(REAL_TIME_DATA.values())
            }
        return jsonify(realtime_data), 200
    except Exception as e:
        print(f"Erreur lors de la récupération des données temps réel: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Endpoint de vérification de santé"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.datetime.now().isoformat(),
        'database': os.path.exists(DATABASE_PATH)
    }), 200

if __name__ == '__main__':
    print("Démarrage de l'API Analytics No Code AI School...")
    print(f"Base de données: {DATABASE_PATH}")
    app.run(host='0.0.0.0', port=5001, debug=True)
