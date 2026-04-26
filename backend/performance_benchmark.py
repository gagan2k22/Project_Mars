"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                            OPEX MANAGER v3.0.0                                ║
║                                                                                ║
║  Project Architect & Lead Developer: Gagan Sharma                            ║
║  Copyright © 2026 Gagan Sharma. All Rights Reserved.                         ║
╚══════════════════════════════════════════════════════════════════════════════╝

SYSTEM SIGNATURE: OPEX_MANAGER_ARCHITECTED_BY_GAGAN_SHARMA_2026
"""

"""
PERFORMANCE BENCHMARK SCRIPT

Measures application startup time and data loading performance.
Provides detailed metrics and optimization recommendations.
"""

import time
import requests
import json
from datetime import datetime

class PerformanceBenchmark:
    def __init__(self):
        self.backend_url = "http://localhost:8000"
        self.frontend_url = "http://localhost:5173"
        self.results = {}
    
    def measure_backend_startup(self):
        """Measure backend startup time"""
        print("\n" + "="*80)
        print("📊 BACKEND STARTUP TIME ANALYSIS")
        print("="*80)
        
        # Backend is already running, measure health check response
        start = time.time()
        try:
            response = requests.get(f"{self.backend_url}/api/health", timeout=5)
            end = time.time()
            
            if response.status_code == 200:
                health_time = (end - start) * 1000
                print(f"✅ Backend Health Check: {health_time:.2f}ms")
                self.results['backend_health'] = health_time
                return True
        except Exception as e:
            print(f"❌ Backend not responding: {e}")
            return False
    
    def measure_api_endpoints(self):
        """Measure API endpoint response times"""
        print("\n" + "="*80)
        print("📊 API ENDPOINT PERFORMANCE")
        print("="*80)
        
        endpoints = [
            ("/api/health", "Health Check"),
            ("/api/budgets/fys", "Fiscal Years"),
            ("/api/master/currencies", "Currency Rates"),
            ("/api/budgets/tracker?page=0&pageSize=100&fy=FY2024", "Budget Tracker"),
            ("/api/budgets/po-details/pending-approvals", "Pending Approvals"),
            ("/api/notifications/unread-count", "Notification Count"),
        ]
        
        api_times = {}
        
        for endpoint, name in endpoints:
            try:
                start = time.time()
                response = requests.get(f"{self.backend_url}{endpoint}", timeout=10)
                end = time.time()
                
                response_time = (end - start) * 1000
                status = "✅" if response.status_code == 200 else "❌"
                
                print(f"{status} {name:30s} {response_time:8.2f}ms  ({response.status_code})")
                api_times[name] = {
                    'time': response_time,
                    'status': response.status_code
                }
                
                time.sleep(0.1)  # Small delay between requests
                
            except Exception as e:
                print(f"❌ {name:30s} FAILED: {e}")
                api_times[name] = {'time': -1, 'status': 'ERROR'}
        
        self.results['api_endpoints'] = api_times
        return api_times
    
    def measure_frontend_load(self):
        """Measure frontend load time"""
        print("\n" + "="*80)
        print("📊 FRONTEND LOAD TIME")
        print("="*80)
        
        try:
            start = time.time()
            response = requests.get(self.frontend_url, timeout=10)
            end = time.time()
            
            load_time = (end - start) * 1000
            print(f"✅ Frontend HTML Load: {load_time:.2f}ms")
            self.results['frontend_load'] = load_time
            
        except Exception as e:
            print(f"❌ Frontend not responding: {e}")
    
    def analyze_slow_queries(self):
        """Analyze which queries are slow"""
        print("\n" + "="*80)
        print("🔍 SLOW QUERY ANALYSIS")
        print("="*80)
        
        if 'api_endpoints' not in self.results:
            return
        
        slow_threshold = 500  # ms
        very_slow_threshold = 1000  # ms
        
        slow_queries = []
        very_slow_queries = []
        
        for name, data in self.results['api_endpoints'].items():
            if data['time'] > very_slow_threshold:
                very_slow_queries.append((name, data['time']))
            elif data['time'] > slow_threshold:
                slow_queries.append((name, data['time']))
        
        if very_slow_queries:
            print("\n🔴 VERY SLOW (>1000ms):")
            for name, time_ms in sorted(very_slow_queries, key=lambda x: x[1], reverse=True):
                print(f"   {name:30s} {time_ms:8.2f}ms")
        
        if slow_queries:
            print("\n🟡 SLOW (>500ms):")
            for name, time_ms in sorted(slow_queries, key=lambda x: x[1], reverse=True):
                print(f"   {name:30s} {time_ms:8.2f}ms")
        
        if not slow_queries and not very_slow_queries:
            print("✅ All queries are fast (<500ms)")
    
    def generate_recommendations(self):
        """Generate optimization recommendations"""
        print("\n" + "="*80)
        print("💡 OPTIMIZATION RECOMMENDATIONS")
        print("="*80)
        
        recommendations = []
        
        # Check API endpoint times
        if 'api_endpoints' in self.results:
            for name, data in self.results['api_endpoints'].items():
                if data['time'] > 1000:
                    if 'Budget Tracker' in name:
                        recommendations.append({
                            'priority': 'HIGH',
                            'issue': f'{name} is very slow ({data["time"]:.0f}ms)',
                            'solution': 'Add database indexes on frequently queried columns'
                        })
                    elif 'Fiscal Years' in name:
                        recommendations.append({
                            'priority': 'MEDIUM',
                            'issue': f'{name} is slow ({data["time"]:.0f}ms)',
                            'solution': 'Cache fiscal years list (changes rarely)'
                        })
        
        # General recommendations
        recommendations.extend([
            {
                'priority': 'HIGH',
                'issue': 'No query result caching',
                'solution': 'Implement Redis caching for frequently accessed data'
            },
            {
                'priority': 'MEDIUM',
                'issue': 'SQLite file I/O overhead',
                'solution': 'Consider PostgreSQL for production (better concurrent access)'
            },
            {
                'priority': 'MEDIUM',
                'issue': 'No database connection pooling',
                'solution': 'Implement connection pooling to reduce overhead'
            },
            {
                'priority': 'LOW',
                'issue': 'Frontend bundle size',
                'solution': 'Enable code splitting and lazy loading'
            }
        ])
        
        # Print recommendations
        for rec in sorted(recommendations, key=lambda x: {'HIGH': 0, 'MEDIUM': 1, 'LOW': 2}[x['priority']]):
            priority_icon = {'HIGH': '🔴', 'MEDIUM': '🟡', 'LOW': '🟢'}[rec['priority']]
            print(f"\n{priority_icon} {rec['priority']} PRIORITY")
            print(f"   Issue: {rec['issue']}")
            print(f"   Solution: {rec['solution']}")
    
    def generate_report(self):
        """Generate comprehensive performance report"""
        print("\n" + "="*80)
        print("📋 PERFORMANCE SUMMARY")
        print("="*80)
        
        if 'api_endpoints' in self.results:
            times = [data['time'] for data in self.results['api_endpoints'].values() if data['time'] > 0]
            if times:
                avg_time = sum(times) / len(times)
                max_time = max(times)
                min_time = min(times)
                
                print(f"\nAPI Response Times:")
                print(f"   Average: {avg_time:.2f}ms")
                print(f"   Fastest: {min_time:.2f}ms")
                print(f"   Slowest: {max_time:.2f}ms")
        
        # Save results to file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"performance_report_{timestamp}.json"
        
        with open(filename, 'w') as f:
            json.dump(self.results, f, indent=2)
        
        print(f"\n✅ Detailed results saved to: {filename}")
    
    def run_full_benchmark(self):
        """Run complete performance benchmark"""
        print("\n" + "="*80)
        print("🚀 OPEX MANAGER PERFORMANCE BENCHMARK")
        print("="*80)
        print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Run all benchmarks
        self.measure_backend_startup()
        self.measure_api_endpoints()
        self.measure_frontend_load()
        self.analyze_slow_queries()
        self.generate_recommendations()
        self.generate_report()
        
        print("\n" + "="*80)
        print("✅ BENCHMARK COMPLETE")
        print("="*80)


if __name__ == "__main__":
    benchmark = PerformanceBenchmark()
    benchmark.run_full_benchmark()
