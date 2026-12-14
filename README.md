<p align="center"><img src="logo.png" alt="Logo Atom" width="120"></p>

# Atom : intégration Home Assistant et cartes

Intégration [HACS](https://hacs.xyz) pour [Atom](https://github.com/zephyroff/atom-ha), un résolveur DNS filtrant compatible AdGuard. Elle apporte à Home Assistant des capteurs, des interrupteurs, des services, des alertes, et dix cartes pour tes tableaux de bord.

Elle fonctionne avec n'importe quel Atom joignable en HTTP : celui de l'[add-on](https://github.com/zephyroff/atom-ha) comme un Atom installé ailleurs (Debian, Arch, Docker). Atom 0.2.4 ou plus est nécessaire.

## Les cartes

![Cartes Lovelace Atom](docs/images/cartes.png)

> Aperçu avec des données de démonstration, rendu hors de Home Assistant : les icônes et le thème peuvent différer chez toi.

## Installation

1. Dans **HACS** : menu à trois points, **Dépôts personnalisés**, ajoute l'adresse de ce dépôt avec le type **Intégration**.
2. Installe **Atom**, puis redémarre Home Assistant.
3. Dans Atom, page **Sécurité**, crée un jeton d'API avec le droit d'écriture, limité à l'adresse de Home Assistant.
4. Dans Home Assistant : **Paramètres**, **Appareils et services**, **Ajouter une intégration**, **Atom**. Saisis l'adresse d'un nœud (`http://IP:3000`) et le jeton.

Il n'y a aucune ressource à ajouter : l'intégration sert et charge les cartes elle-même. Si elles n'apparaissent pas dans le sélecteur de cartes, recharge la page sans le cache (Ctrl+F5).

Home Assistant 2024.11 ou plus récent est nécessaire. L'intégration se connecte à **un** nœud et voit le cluster à travers lui : si ce nœud s'arrête, les entités deviennent indisponibles. Elle interroge Atom toutes les 30 s (réglable de 10 à 300 s dans les options).

## Cartes disponibles

| Carte | Contenu |
| --- | --- |
| `atom-stats-card` | Requêtes, part bloquée, latence, cache, courbe des 24 h |
| `atom-cluster-card` | État, version, latence et horloge de chaque nœud |
| `atom-health-card` | Alertes de santé |
| `atom-pause-card` | Interrupteur du filtrage, pauses, compte à rebours |
| `atom-clients-card` | Clients et groupes, coupure d'Internet |
| `atom-top-card` | Domaines les plus demandés ou bloqués, clients les plus actifs |
| `atom-log-card` | Dernières requêtes, autorisation d'une heure (administrateurs) |
| `atom-upstreams-card` | État et latence des upstreams |
| `atom-check-card` | Testeur de domaine |
| `atom-chips-card` | Pastilles d'état |

Chaque carte a un éditeur visuel. En YAML :

```yaml
type: custom:atom-chips-card
chips: [toggle, pct, cluster, alert, paused, dns, latency, cut]
```

```yaml
type: custom:atom-top-card
kind: blocked   # blocked, domains ou clients
limit: 5
```

Le jeton reste dans Home Assistant : il n'est jamais envoyé au navigateur. Le journal et le testeur de domaine passent par l'intégration, et le journal n'est visible que des administrateurs.

## Entités

Les identifiants commencent par `atom_` :

- **Capteurs :** `queries`, `blocked`, `blocked_percent`, `latency`, `cache_hit`, `rules`, `hourly`, `pause_until`, `nodes_online`, `problems`, `cert_days`.
- **Capteurs binaires :** `dns`, `filtering`, `version_mismatch`.
- **Commandes :** `switch.atom_filtering`, boutons de pause, de reprise, de vidage du cache et de synchronisation des listes.
- **Version :** `update.atom_version`.
- **Par nœud, upstream, client et groupe :** connectivité et latence, et un `switch.atom_internet_…` par client et par groupe (activé = Internet autorisé).

## Services

| Service | Rôle |
| --- | --- |
| `atom.pause` | Met le filtrage en pause (`minutes`) |
| `atom.allow_domain` | Autorise un domaine (`domain`, `minutes`) |
| `atom.block_client` | Coupe Internet ou le réseau local (`minutes`, `internet`, `lan`) |
| `atom.unblock_client` | Rétablit l'accès |
| `atom.suspend_filters` | Suspend le filtrage d'un client ou groupe (`minutes`) |
| `atom.resume_filters` | Rétablit le filtrage |

Couper les écrans des enfants pendant 10 heures :

```yaml
action: atom.block_client
target:
  entity_id: switch.atom_internet_group_enfants
data:
  minutes: 600
```

## Alertes

Un événement `atom_problem` (`level`, `scope`, `text`) est déclenché quand une alerte de santé apparaît :

```yaml
automation:
  - alias: Alerte Atom
    trigger:
      - platform: event
        event_type: atom_problem
    action:
      - action: notify.notify
        data:
          message: "Atom : {{ trigger.event.data.scope }} · {{ trigger.event.data.text }}"
```

## Mettre à jour

Depuis HACS, puis redémarre Home Assistant.

## Pour le développement

| Chemin | Contenu |
| --- | --- |
| `custom_components/atom/` | Intégration (Python) |
| `custom_components/atom/www/atom-cards.js` | Cartes, source unique, sans build ni dépendance |
| `hacs.json` | Description pour HACS |

Après une modification, augmente `version` dans `custom_components/atom/manifest.json`.
