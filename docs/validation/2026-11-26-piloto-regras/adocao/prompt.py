"""Emite um único estímulo sintético; não inicia processos nem lê configuração."""
from pathlib import Path
import sys

labels = {'produzir': 'Produzir', 'consumir': 'Consumir — nova sessão no mesmo projeto',
          'editorial': 'Editorial — sessão e projeto novos'}
if len(sys.argv) != 2 or sys.argv[1] not in labels:
    sys.exit('uso: prompt.py produzir|consumir|editorial')
blocks = Path(__file__).with_name('prompts.md').read_text(encoding='utf-8').strip().split('\n\n')
heads = ['**' + label + '**' for label in labels.values()]
if blocks[1::2] != heads or len(blocks) != 7 or any('\n' in p for p in blocks[2::2]):
    sys.exit('estrutura de prompts inesperada')
print(dict(zip(heads, blocks[2::2]))['**' + labels[sys.argv[1]] + '**'])
