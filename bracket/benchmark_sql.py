import os
import django
import matplotlib.pyplot as plt

# Ustaw Django settings i inicjalizacja
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "bracket.settings")
django.setup()

from django.test import Client
from django.db import connection, reset_queries


def measure_sql_for_view(view_path="/profile/", username="piotrek", password="piotrek", repetitions=30):
    client = Client()
    client.login(username=username, password=password)

    query_counts = []
    total_times = []

    for _ in range(repetitions):
        reset_queries()
        response = client.get(view_path)

        total_sql_time = sum(float(q["time"]) for q in connection.queries)
        total_queries = len(connection.queries)

        query_counts.append(total_queries)
        total_times.append(total_sql_time)

    return query_counts, total_times

def plot_sql_times(view_path="/profile/", repetitions=30):
    # Wykonanie pomiarów
    query_counts, total_times = measure_sql_for_view(view_path=view_path, repetitions=repetitions)

    # Średnie
    average_time = sum(total_times) / len(total_times)
    average_queries = int(query_counts[0]) if query_counts else 0

    # Rysowanie wykresu czasu zapytań SQL
    plt.figure(figsize=(8, 5))
    plt.plot(total_times, marker='o', color='orange')
    plt.axhline(y=average_time, color='r', linestyle='--', label=f'Średni czas: {average_time:.4f}s')

    # Tytuł z liczbą zapytań
    plt.title(f"(Dla {view_path}) Czas zapytań SQL (liczba zapytań: {average_queries})")
    plt.xlabel("Powtórzenie")
    plt.ylabel("Czas (s)")
    plt.legend()
    plt.tight_layout()
    plt.show()
    plt.savefig("requests.png")

if __name__ == "__main__":
    plot_sql_times(view_path="/teams/join-team/",repetitions=100)
