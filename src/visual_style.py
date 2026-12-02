"""Shared model names and accessible colours for the paper and presentation."""
MODEL_ORDER = ['gpt61sol', 'gpt56sol', 'deepseek', 'glm54', 'seed21', 'bioclip']
MODEL_NAMES = {'gpt61sol':'GPT-6.1-Sol','gpt56sol':'GPT-5.6-Sol',
               'deepseek':'DeepSeek-V4.1-Flash','glm54':'GLM-5.4',
               'seed21':'Seed-2.1-Pro-0915','bioclip':'BioCLIP'}
SHORT_NAMES = {'gpt61sol':'GPT-6.1','gpt56sol':'GPT-5.6','deepseek':'DeepSeek',
               'glm54':'GLM-5.4','seed21':'Seed-2.1','bioclip':'BioCLIP'}
MODEL_COLORS = dict(zip(MODEL_ORDER, ['#0072B2','#E69F00','#CC79A7','#D55E00','#009E73','#596273']))
INK, MUTED, ACCENT = '#183448', '#596e7d', '#0072B2'
GROUP_LABELS = ['Plants','Insects','Birds','Reptiles','Mammals','Fungi',
                'Amphibians','Molluscs','Arachnids','Ray-finned fish']
