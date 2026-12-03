# Repositório do projeto

Endereço público: https://github.com/Mariohanijar/minic

Inclua esse link na entrega do Classroom para o professor acessar o código.
O repositório contém o software, os testes, exemplos, gramáticas, evidências,
README e documentação de apoio. O PDF e os arquivos de apresentação são
entregáveis separados.

## Baixar e testar

```powershell
git clone https://github.com/Mariohanijar/minic.git
cd minic
python main.py testar
python -m unittest discover -s tests -v
```

## Enviar alterações posteriores

Após editar e testar o código, execute na cópia local:

```powershell
git add .
git commit -m "Descreve a alteracao realizada"
git push origin main
```

Use a autenticação normal da sua conta quando o Git solicitar. A documentação
de fontes e assistência está em FONTES.md e deve acompanhar o código.
