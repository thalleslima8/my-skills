# Portuguese adaptation (pt-BR)

The twelve flags, the limits (20 words in a procedure, 25 in descriptive text, six sentences in a paragraph, three nouns in a cluster) and the four modes are the same. Only the signals change. The word lists are samples, not a dictionary.

| ID | What to look for in Portuguese | Fix |
|---|---|---|
| V1 | *utilizar, efetuar, realizar, proporcionar, visando, a fim de, aproximadamente, necessitar, inúmeros*. *Poder* with two meanings (chance or permission) | *usar, fazer, dar, para, para, cerca de, precisar, muitos*. For chance write *é possível*. For permission write *é permitido* |
| V2 | Pretérito perfeito composto (*tem feito*), mais-que-perfeito composto (*tinha feito*), gerúndio progressivo (*está sendo processado*, *estará fazendo*), futuro do pretérito (*faria*), subjuntivo (*se fizer*, *que faça*) | Use only presente, pretérito perfeito simples, futuro com *vai* + infinitivo, imperativo, infinitivo, and a particípio as an adjective (*a válvula fechada*) |
| V3 | *O arquivo é apagado*, *foi apagado*, *apaga-se o arquivo*, *deve-se reiniciar* | Name the actor: *O script apaga o arquivo.* In a procedure use the imperative. Do not invent an actor |
| V4 | Two actions joined by *e*, *depois*, *em seguida*, a comma | One instruction per sentence, except two simultaneous actions |
| V5 | A chain of more than three nouns with *de*: *endpoint de renovação de token de autenticação de usuário* | *O endpoint que renova o token do usuário.* |
| V6 | Missing article or *que*: *Execute script após instalação* | *Execute o script depois que você instalar o programa.* *Certifique-se de que o arquivo existe.* |
| V7 | Over 20 words in a procedure, over 25 in descriptive text | Split the sentence |
| V8 | Idiomatic verb expressions: *dar uma olhada, levar em conta, colocar no ar, dar conta de, dar start, derrubar o serviço* | *ver, considerar, publicar, conseguir, iniciar, parar o serviço*. A technical verb (*rodar uma migração*) stays when the project uses it with one meaning |
| V9 | *realizar a validação de, efetuar a instalação de, fazer a análise de, dar início a* | *validar, instalar, analisar, começar* |
| V10 | `;` in prose | Period and a new sentence |
| V11 | *talvez possa eventualmente, em certos casos pode ser que, aparentemente tende a* | Say what is known, or *A causa não é conhecida.* |
| V12 | *poderoso, robusto, transparente, intuitivo, moderno, de ponta, fácil, simples* | Delete it, or give a fact that the reader can check |

| Before | After |
|---|---|
| O serviço foi refatorado, o que potencialmente deve torná-lo bem mais robusto; a lógica antiga de retry foi removida. | A equipe refatorou o serviço. A lógica antiga de retry não existe mais. |
| Utilize a CLI para configurar o ambiente e depois dê início à migração. | 1. Use a CLI para instalar o ambiente.<br>2. Inicie a migração. |

Keep the project's glossary terms and English technical names (*commit, branch, endpoint, token*) as they are. Do not translate a name that the code or the glossary uses. The reply to a Portuguese user is plain pt-BR with no mixed English words except these technical names.

