import type en from "../en/legal"
import type { Translation } from "../../types"

export default {
  notice: {
    title: "Avant de commencer",
    intro: "VITA Launcher est un gestionnaire de projets. Il réunit des projets de la communauté en un seul endroit, puis les télécharge, les compile et les démarre, pour que vous n’ayez pas à le faire à la main. Il liste aussi les serveurs VITA et connecte le jeu à celui que vous choisissez.",
    points: {
      game: "<b>Vous devez fournir le jeu.</b> VITA Launcher n’inclut, ne télécharge, n’héberge ni ne distribue aucun jeu, aucun build de jeu, aucun exécutable de jeu, aucun fichier de jeu ni aucun autre contenu de jeu protégé par le droit d’auteur. Il fonctionne uniquement avec une copie d’un jeu que vous possédez et que vous fournissez vous-même, depuis un dossier de votre propre PC. Sans elle, il ne peut exécuter aucun projet qui a besoin de ce jeu.",
      responsibility: "<b>Vous êtes responsable de ce qui se passe.</b> Les projets qu’il gère sont des logiciels tiers créés par d’autres personnes. VITA Launcher récupère leur code source là où leurs auteurs le publient, le compile et l’exécute sur votre PC à votre demande. Il n’examine, ne certifie ni ne garantit aucun projet. Vous seul décidez de ce que vous ajoutez, installez, compilez et exécutez, et vous en êtes seul responsable, ainsi que de toutes les conséquences, y compris pour votre PC, vos données, vos comptes et les droits d’autrui. Cela comprend le droit d’utiliser les fichiers de jeu que vous fournissez, et le respect des lois, licences et conditions qui s’appliquent à vous.",
      code: "<b>Exécution de code.</b> Compiler un projet exécute ses scripts de build et compile son code. Lancer un projet exécute son programme. Les deux peuvent lire et modifier les fichiers auxquels vous avez accès, utiliser le réseau et utiliser votre matériel. VITA Launcher affiche ces avertissements avant le premier import de dépôt ou de ZIP, avant une mise à jour, et avant qu’un agent IA puisse agir. Accepter un avertissement est votre décision et votre responsabilité.",
      warranty: "<b>Aucune garantie.</b> VITA Launcher est un logiciel libre, fourni « tel quel », sans garantie d’aucune sorte, expresse ou implicite, comme le prévoient les sections 15 et 16 de la licence publique générale GNU version 3. Ses auteurs et contributeurs ne sont pas responsables des dommages ou pertes résultant de son utilisation, ou de l’utilisation de tout projet qu’il gère.",
      affiliation: "<b>Aucune affiliation.</b> VITA Launcher n’est ni affilié, ni soutenu par, ni lié à Rockstar Games, Take-Two Interactive ou tout autre éditeur ou développeur de jeux, y compris l’éditeur du jeu visé par ces projets de la communauté. Les titres, noms et marques de jeux appartiennent à leurs propriétaires. Les noms et descriptions des projets appartiennent à leurs auteurs.",
      licence: "<b>Licence et forks.</b> VITA Launcher est placé sous la licence publique générale GNU version 3 ou ultérieure (voir LICENSE). Vous pouvez le forker, le modifier et le redistribuer selon cette licence. Toute version que vous distribuez doit rester sous GPL, inclure son code source, conserver les mentions de droit d’auteur et de licence, créditer les auteurs et indiquer ce que vous avez modifié. C’est un fork de VILauncher, de l’équipe VIPortLive, lui-même un fork de Mandyhub, et leurs droits d’auteur et crédits sont conservés.",
      takedowns: "<b>Retraits.</b> Lorsqu’un projet est retiré, VIPortLive le signale et VITA Launcher le masque par défaut. Le joueur peut l’afficher, mais il ouvre alors la page de VIPortLive et ne peut plus être installé ni mis à jour depuis le lanceur. Une copie que le joueur a déjà installée reste sur son PC : elle reste listée et peut toujours être jouée, et le lanceur ne vérifie plus les mises à jour de son dépôt ni n’y récupère quoi que ce soit. VITA Launcher n’héberge le code d’aucun projet ; les demandes de retrait doivent donc être adressées à l’hébergeur où se trouve le code, et à VIPortLive pour la liste.",
      data: "<b>Vos données.</b> Les paramètres, sauvegardes et projets sont stockés sur votre PC, dans les dossiers indiqués dans le README. Quand vous entrez sur un serveur, votre pseudo, votre adresse IP et ce que fait votre personnage dans le jeu (comme sa position) parviennent à ce serveur et, selon ce qu’il relaie, à ses joueurs ; les serveurs sont tenus par d’autres personnes. Ouvrir la liste des serveurs contacte la liste et chacun de ses serveurs, qui voient votre adresse IP. VITA Launcher n’envoie aucune autre donnée personnelle. Son bouton de rapport de problème construit un texte sur votre PC et ouvre pour vous une page de ticket GitHub ; vous choisissez de l’envoyer ou non, et vous pouvez le relire d’abord. Les noms et vos dossiers sont retirés des rapports avant que vous ne les voyiez.",
    },
    closing: "En utilisant VITA Launcher, vous confirmez avoir lu cet avis et en accepter les termes.",
    translationNote: "Cette traduction est fournie à titre indicatif uniquement. En cas de différence avec l’avis en anglais, c’est l’avis en anglais qui s’applique.",
    agree: "J’ai compris et j’accepte",
    quit: "Quitter",
  },
  responsibility: {
    risks: "Ce qui peut arriver",
    accept: "J’ai compris, et j’assume la responsabilité de ce que cela fait sur mon PC.",
    importRepo: {
      title: "Avant d’importer ce projet",
      body: "Importer un dépôt télécharge son code et l’exécute sur ce PC. Ses scripts de build et les programmes qu’il compile peuvent lire et modifier les fichiers auxquels vous avez accès, utiliser le réseau et utiliser votre carte graphique. VITA Launcher vérifie les fichiers de jeu du dépôt et la liste des projets vérifiés, mais ne peut pas rendre un code inconnu sûr. N’importez que des dépôts de confiance, et lisez le code si vous le pouvez.",
      risks: {
        build: "Il exécute des scripts de build et compile le code.",
        download: "Il peut télécharger davantage de code et d’outils.",
        write: "Il peut écrire dans les dossiers où votre compte utilisateur peut écrire.",
        saves: "Les sauvegardes que VITA Launcher conserve sont séparées et un import n’y touche pas, mais le code du projet lui-même pourrait le faire.",
      },
    },
    agentAccess: {
      title: "Laisser les agents IA aider pour les builds ?",
      body: "Activer cette option permet à des agents IA (par exemple Claude Code ou opencode) de lire les journaux et les projets de ce lanceur, et, quand vous confirmez chaque étape, d’appliquer un correctif au code source d’un projet et d’exécuter son build. Un agent peut faire des erreurs, et son correctif s’exécute sur ce PC.",
      risks: {
        read: "Les agents lisent les journaux et les noms de dossiers. Votre nom d’utilisateur est retiré de ce qui est affiché.",
        scope: "Les correctifs ne touchent que le dossier source propre au projet.",
        confirm: "Chaque modification demande votre confirmation. Rien n’est commité ni poussé.",
        off: "Vous pouvez désactiver cette option à tout moment.",
      },
    },
    agentPatch: {
      title: "Appliquer ce correctif ?",
      body: "Ce correctif va modifier le code source du projet et exécuter son build sur ce PC. Les sauvegardes ne sont pas touchées. Le correctif est écrit par un agent et n’a pas été relu par les auteurs du projet.",
    },
  },
} satisfies Translation<typeof en>
