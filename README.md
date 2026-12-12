# LudoRadar BR — Auto-Sync Online (a cada 2 horas, grátis no GitHub)

Este pacote faz o seu app **LudoRadar BR** atualizar preços e estoques sozinho a cada 2 horas usando **GitHub Actions** (100% gratuito).

## Passo a passo (leva 3 minutos)

1. Crie uma conta gratuita no **GitHub** (https://github.com) se ainda não tiver.
2. Clique em **New repository** (Novo repositório):
   - Nome sugerido: `ludoradar-sync`
   - Marque como **Public** (para o app conseguir ler o `precos.json` sem login).
3. Suba todos os arquivos deste ZIP para o repositório (mantenha a pasta `.github/workflows/update_prices.yml`).
4. No repositório no GitHub, vá na aba **Actions** → clique em **Atualizar Precos LudoRadar BR** → clique em **Run workflow** para rodar a primeira vez agora (depois ele roda sozinho a cada 2 horas).
5. Abra o app **LudoRadar BR** no celular → toque no botão de **Sincronizar** → cole esta URL no campo **URL pública do arquivo precos.json** (trocando `SEU_USUARIO` pelo seu usuário do GitHub):

```
https://raw.githubusercontent.com/SEU_USUARIO/ludoradar-sync/main/precos.json
```

6. Toque em **Sincronizar Agora** e deixe marcada a opção **Atualizar automaticamente ao abrir e a cada 2h**.

## Dica: mesclando com os cupons do Gemini (Amazon, ML, Shopee, TikTok Shop)
- O robô do GitHub verifica automaticamente as lojas especializadas brasileiras (Fácil Shopping, Bravo Jogos, Cangaia, Caixinha, Caldeirão, Masmorra, Playeasy, Metrópole, Asmodee, Grok).
- Quando o chat do Gemini mandar um cupom novo ou oferta do 12.12 da Amazon/ML/Shopee/TikTok Shop, você pode usar o botão **Colar e Aplicar (1 Toque)** direto no app — ou colar dentro do `manual_overrides.json` no GitHub para atualizar todos os seus aparelhos.
