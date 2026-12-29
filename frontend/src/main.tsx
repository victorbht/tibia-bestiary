import {editableTarget,isHuntReport} from './commandSearch.mjs';
import type {Command} from './commandSearch.mjs';
import HuntPreviewProgress from './HuntPreviewProgress';
import lazyPage from './lazyPage';
import useWorkspaceHistory from './useWorkspaceHistory';
import {setWorkspaceRoute,workspacePages} from './workspaceRoutes.mjs';
import {PageStateProvider,usePageState} from './pageState';
import {readHuntHistoryFocus,type HuntHistoryFocus} from './huntHistoryFocus.mjs';
import GettingStarted from './GettingStarted';
import FilterDisclosure from './FilterDisclosure';
import Dialog from './Dialog';
const MyJourney=React.lazy(()=>import('./MyJourney'));
import type {JourneyItem} from './MyJourney';
import RecoveryBoundary from './RecoveryBoundary';
import {requestJson,ApiError} from './httpRequest.mjs';
import LetterTools from './LetterTools';
import {BossPersonalFilters,BossReadinessBadge,BossPersonalAccess} from './BossReadiness';
import {bossReadiness} from './bossEligibility';
import './bossAppearance.css';
import {bossAppearanceOptions, matchesBossAppearance} from './bossAppearance.mjs';
const LiveHuntMonitor=React.lazy(()=>import('./LiveHuntMonitor'));
const WeeklyHuntComparison=lazyPage(()=>import('./WeeklyHuntComparison'),'Comparando suas hunts…');
import CharacterStamina from './CharacterStamina';
import {syncCharacterLevel,levelSyncEvent,type LevelSync} from './levelSyncClient';
import WorldSelect from './WorldSelect';
import TechnicalPreview from './TechnicalPreview';
import {Bounties,Blessings,CharmPlanner} from './PlanningTools';
import BestiaryIndicators from './BestiaryIndicators';
import BestiaryPager from './BestiaryPager';
const CommunityDirectory=React.lazy(()=>import('./CommunityDirectory'));
const CharacterEquipment=lazyPage(()=>import('./CharacterEquipment'),'Preparando seus equipamentos…');
import './collectedItems.css';
import {TrendingUp,Coins} from 'lucide-react';
const MarketConsole=lazyPage(()=>import('./MarketConsole'),'Carregando o Mercado…');
const CollectorMonitor=lazyPage(()=>import('./CollectorMonitor'),'Carregando o monitor de coleta…');
import {openMarket} from './marketNavigation';
const ItemCatalog=lazyPage(()=>import('./ItemCatalog'),'Carregando o catálogo de itens…');
import HuntEquipmentAdvice from './HuntEquipmentAdvice';
import type {CharacterEquipment as Equipment} from './equipment.mjs';
import CharacterSkillSummary from './CharacterSkillSummary';
import {skillDefinitions, genderLabel, type CharacterSkills} from './characterProfile.mjs';
import WorldBoard, {WorldBoardNotice} from './WorldBoard';
import DashboardSummary from './DashboardSummary';
import CompletionCelebration from './CompletionCelebration';
import {publishCompletionRewards} from './completionRewards.mjs';
import DashboardNextAction from './DashboardNextAction';
import {WeeklyKillsSummary} from './DashboardProgressCards';
import DashboardHero from './DashboardHero';
const CharacterShareCard = React.lazy(() => import('./CharacterShareCard'));
import {characterSummary, type CharacterSummary} from './characterSummary.mjs';
import {useQuestAccess} from './QuestAccess';
import React, { useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  AlertCircle,
  Archive,
  ArrowLeftRight,
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  BarChart3,
  Bird,
  Bug,
  Check,
  ChevronDown,
  ChevronRight,
  CircleHelp,
  Clock,
  Copy,
  Database,
  Download,
  Droplets,
  FileText,
  Fish,
  Flame,
  FolderOpen,
  Ghost,
  Gem,
  History,
  Leaf,
  LayoutDashboard,
  LayoutGrid,
  List,
  MapPin,
  Menu,
  Mountain,
  PawPrint,
  PanelLeftClose,
  PanelLeftOpen,
  RefreshCw,
  RotateCcw,
  Search,
  Pencil,
  ShieldCheck,
  Skull,
  Sparkles,
  Star,
  Target,
  Swords,
  Trophy,
  Upload,
  User,
  UserPlus,
  Users,
  Waves,
  X,
} from "lucide-react";
import "./styles.css";
import "./platformUx.css";
import "./dashboardFinish.css";
import "./catalogFinish.css";
import "./bestiaryCompact.css";
import "./interactionUx.css";
import { ThemeProvider } from "./Theme";
import { accessToken, OnlineGate, useOnline, useAdmin } from "./online";
import VocationIcon from "./VocationIcon";
const PersonalizedHunts=lazyPage(()=>import('./PersonalizedHunts'),'Preparando sugestões de hunts…');
const WeeklyHuntPlanner=lazyPage(()=>import('./WeeklyHuntPlanner'),'Carregando suas weekly tasks…');
import StreakCard from "./StreakCard";
import BestiaryGrid from "./BestiaryGrid";
import TrackerNavigation from "./TrackerNavigation";
import PageTransition from "./PageTransition";
import QuickHuntButton from "./QuickHuntButton";
import MobileNavigation from "./MobileNavigation";
import DetailSections from "./DetailSections";
const CommandPalette=lazyPage(()=>import('./CommandPalette'),'Preparando a busca rápida…');
const Preferences=lazyPage(()=>import('./Preferences'),'Carregando suas configurações…');
import {PwaProvider} from "./Pwa";
const Faq=lazyPage(()=>import('./Faq'),'Abrindo a ajuda…');
import QuestChecklist,{QuestAccessProvider,QuestAccessBadge,QuestOverview,openQuestChecklist} from "./QuestAccess";
import PartyShare from "./PartyShare";
import StaminaCalculator from "./StaminaCalculator";
import RashidDaily, {type RashidReference} from "./RashidDaily";
import CreatureDrops, {type DropsReference} from "./CreatureDrops";
const loadDailyRashid = () => api<RashidReference>("/daily-rashid");
const loadBossDrops = (id:number) => api<DropsReference>(`/bosses/${id}/drops`);
const loadCreatureDrops = (id:number) => api<DropsReference>(`/creatures/${id}/drops`);
import CreatureLoading from "./CreatureLoading";
import HuntSpotSelector, {type SpotSuggestion, type SpotOption} from "./HuntSpotSelector";
import HuntSpotComparison, {type SpotComparison} from "./HuntSpotComparison";
import CreatureCombatDetails, { type CreatureCombatReference } from "./CreatureCombatDetails";
const loadCreatureCombat = (id: number) => api<CreatureCombatReference>(`/creatures/${id}/combat`);
import { pageNavigation } from "./navigation";
import { nextBossStage, closestBossStages, compareNextBossReward } from "./bossObjectives";
import BossDetails, { type BossReference } from "./BossDetails";
const HuntTransferPanel=lazyPage(()=>import('./HuntTransferPanel'),'Preparando a transferência…');
const loadBossReference = (id:number) => api<BossReference>(`/bosses/${id}/details`);
import { unitLootValue, valuationLabels, type Valuation } from "./lootValuation";
import HuntLootPanel, { lootEdits } from "./HuntLootPanel";
import { preferredNpcGroup, matchesNpcBuyer, djinnLabel } from "./npcGroups";
import type { HuntImpactData } from "./HuntImpact";
import {MapSpotButton, openWorldMap, type MapFocus} from './MapLink';
const WorldMap = React.lazy(() => import('./WorldMap'));
const ImbuementCalculator = React.lazy(() => import("./ImbuementCalculator"));
const loadHuntImpact = () => import("./HuntImpact");
const HuntImpactPanel = React.lazy(loadHuntImpact);

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

type Character = {
  cosmetics?:{avatar?:string|null;rewards?:Record<string,{status:string}>};
  equipment?: Equipment;
  gender?: "male"|"female"|null;
  skills?: CharacterSkills;
  owner_id?:string|null;
  id: number;
  is_main?: boolean;
  name: string;
  world?: string | null;
  level: number;
  vocation?: string | null;
};

type Creature = {
  id: number;
  name: string;
  bestiary_class?: string | null;
  difficulty?: string | null;
  kills_required: number;
  stage_1_kills?: number;
  stage_2_kills?: number;
  stage_3_kills?: number;
  charm_points: number;
  image_url?: string | null;
};

type BestiaryItem = {
  events?: string[];
  creature_id: number;
  name: string;
  bestiary_class?: string | null;
  difficulty?: string | null;
  image_url?: string | null;
  kills: number;
  kills_required: number;
  stage_1_kills?: number;
  stage_2_kills?: number;
  stage_3_kills?: number;
  current_stage?: number;
  remaining_kills: number;
  progress_percent: number;
  charm_points: number;
  base_charm_points_earned?: number;
  animus_mastery?: boolean;
  animus_xp_bonus?: number;
  echo_warden_completed?: boolean;
  echo_warden_charm_points?: number;
  echo_warden_charm_points_earned?: number;
  total_charm_points_earned?: number;
  completed: boolean;
};

type Dashboard = {
  character_id: number;
  summary: {
    total_creatures: number;
    completed: number;
    in_progress: number;
    not_started: number;
    base_charm_points_earned?: number;
    charm_points_earned: number;
    animus_masteries?: number;
    animus_xp_bonus?: number;
    echo_warden_completed?: number;
    echo_warden_charm_points_earned?: number;
  };
  priority: Array<{
    creature_id: number;
    name: string;
    bestiary_class?: string | null;
    difficulty?: string | null;
    image_url?: string | null;
    kills: number;
    kills_required: number;
    stage_1_kills?: number;
    stage_2_kills?: number;
    stage_3_kills?: number;
    current_stage?: number;
    remaining_kills: number;
    progress_percent: number;
    charm_points: number;
    kills_per_charm: number;
  }>;
};

type Boss = {
  id: number;
  name: string;
  category: "Bane" | "Archfoe" | "Nemesis" | string;
  stage_1_kills: number;
  stage_2_kills: number;
  stage_3_kills: number;
  stage_1_points: number;
  stage_2_points: number;
  stage_3_points: number;
  image_url?: string | null;
};

type BosstiaryItem = {
  required_level?: number | null;
  recommended_level?: number | null;
  level_note?: string | null;
  appearance_types?: string[];
  appearance_sources?: string[];
  boss_id: number;
  name: string;
  category: "Bane" | "Archfoe" | "Nemesis" | string;
  image_url?: string | null;
  kills: number;
  kills_required: number;
  stage_1_kills: number;
  stage_2_kills: number;
  stage_3_kills: number;
  stage_1_points: number;
  stage_2_points: number;
  stage_3_points: number;
  current_stage: number;
  remaining_kills: number;
  progress_percent: number;
  boss_points_earned: number;
  boss_points_total: number;
  completed: boolean;
};

type BosstiaryDashboard = {
  summary: {
    total: number;
    completed: number;
    in_progress: number;
    boss_points_earned: number;
    boss_points_total: number;
    kills_earned: number;
    kills_total: number;
  };
  priority: BosstiaryItem[];
};

type HuntPreviewItem =
  | {
      matched: true;
      name: string;
      creature_id?: number;
      boss_id?: number;
      catalog?: "bosstiary";
      previous_kills: number;
      added_kills: number;
      significant_kills: number;
      new_kills: number;
      kills_required: number;
      remaining_kills: number;
      progress_percent: number;
      completed: boolean;
      kills_per_hour?: number | null;
    }
  | {
      matched: false;
      name: string;
      kills: number;
      kills_per_hour?: number | null;
    };

type HuntSummary = {
  session_data?: string | null;
  session?: string | null;
  raw_xp_gain?: number | null;
  raw_xp_per_hour?: number | null;
  profit_per_hour?: number | null;
  xp_gain?: number | null;
  loot?: number | null;
  supplies?: number | null;
  balance?: number | null;
  duration_seconds: number;
  kills_per_hour?: number | null;
  total_kills: number;
  significant_kills: number;
  significant_kills_known?:boolean;
  matched_creatures: number;
  unmatched_creatures: number;
  looted_item_types: number;
  looted_item_quantity: number;
  collected_gold: number;
};

type HuntLootItem = {
  name: string;
  amount: number;
  unit_market_value?: number | null;
  market_value_updated_at?: string | null;
  unit_npc_value?: number | null;
  npc_buyers?: string[];
  npc_sale_only?: boolean;
  is_relevant?: boolean;
  relevance?: LootRelevanceTag[];
};

type LootRelevanceTag = {
  key: "imbuement" | "weekly_task" | "loot_value";
  label: string;
  detail: string;
  source_url: string;
  quantity_min?: number | null;
  quantity_max?: number | null;
};

type LootTrackerItem = {
  name: string;
  total_amount: number;
  hunt_count: number;
  duration_seconds: number;
  amount_per_hour?: number | null;
  average_per_hunt: number;
  max_amount_in_hunt: number;
  first_seen_at: string;
  last_seen_at: string;
  is_relevant: boolean;
  relevance: LootRelevanceTag[];
  unit_market_value?: number | null;
  market_value_updated_at?: string | null;
  unit_npc_value?: number | null;
  total_npc_value?: number | null;
  npc_buyers?: string[];
  npc_sale_only?: boolean;
  npc_source_url?: string | null;
};

type LootTrackerResponse = {
  summary: {
    total_hunts: number;
    hunts_with_loot: number;
    tracked_item_types: number;
    relevant_item_types: number;
    total_item_quantity: number;
    total_duration_seconds: number;
    estimated_npc_value: number;
    estimated_market_value?: number;
    market_priced_item_types?: number;
    priced_item_types: number;
    npc_sale_only_item_types: number;
    npc_sale_only_value: number;
  };
  items: LootTrackerItem[];
};

type PawFurHuntMatch = {
  task_slug: string;
  task_name: string;
  amount: number;
  current_kills: number;
  suggested_kills: number;
  applied_kills: number;
  new_kills: number;
  remaining_kills: number;
  matched_creatures: Array<{ name: string; kills: number }>;
};

type HuntDifferential = {
  detected: boolean;
  previous_import_id: number;
  previous_import_count?: number;
  previous_import_ids?: number[];
  uncovered_periods?: string[];
  fully_imported?: boolean;
  previous_session_data?: string | null;
  original_session_data?: string | null;
  applied_session_data: string;
  duration_seconds: number;
};

type HuntImport = {
  spot_slug?: string | null;
  spot?: SpotOption | null;
  id: number;
  character_id: number;
  content_hash: string;
  created_at: string;
  summary: HuntSummary;
  loot_items: HuntLootItem[];
};

type HuntImportDetail = HuntImport & {
  items: HuntPreviewItem[];
  raw_text: string;
};

type HuntImportEditResponse = {
  updated: {
    name: string;
    old_hunt_kills: number;
    new_hunt_kills: number;
  };
  progress: {
    name: string;
    creature_id: number;
    previous_kills: number;
    old_hunt_kills: number;
    new_hunt_kills: number;
    new_kills: number;
  } | null;
  import: HuntImportDetail;
};

type HuntPlannerCreature = {
  creature_id: number;
  name: string;
  bestiary_class?: string | null;
  difficulty?: string | null;
  image_url?: string | null;
  density: string;
  density_weight: number;
  kills: number;
  kills_required: number;
  remaining_kills: number;
  progress_percent: number;
  charm_points: number;
  completed: boolean;
  useful: boolean;
  is_target: boolean;
};

type HuntPlannerSuggestion = {
  map_point?: {id:string;x:number;y:number;z:number}|null;
  slug: string;
  name: string;
  location: string;
  recommended_level: string;
  access_notes: string;
  tags: string[];
  confidence: string;
  source: string;
  score: number;
  useful_creatures_count: number;
  useful_charm_points: number;
  useful_remaining_kills: number;
  creatures: HuntPlannerCreature[];
  missing_from_catalog: string[];
};

type HuntPlannerResponse = {
  target: {
    creature_id: number;
    name: string;
    bestiary_class?: string | null;
    difficulty?: string | null;
    image_url?: string | null;
  };
  suggestions: HuntPlannerSuggestion[];
};

type PawFurTask = {
  slug: string;
  name: string;
  creatures: string[];
  level_min: number;
  level_max?: number | null;
  level_range: string;
  amount: number;
  experience: number;
  task_points: number;
  earned_task_points: number;
  boss?: string | null;
  location?: string | null;
  repeat_limit?: number | null;
  kills: number;
  remaining_kills: number;
  progress_percent: number;
  completed_runs: number;
  boss_killed: boolean;
  active: boolean;
  eligible: boolean;
  source_url: string;
};

type PawFurOverview = {
  source: { name: string; url: string };
  summary: {
    task_points: number;
    current_rank: { name: string; task_points: number; level: number; experience: number };
    next_rank?: { name: string; task_points: number; level: number; experience: number } | null;
    completed_runs: number;
    bosses_killed: number;
    eligible_tasks: number;
    active_tasks: number;
    boss_points_note: string;
  };
  tasks: PawFurTask[];
};

type Toast = {
  tone: "ok" | "error" | "info";
  message: string;
};

type SortKey =
  | "name"
  | "status"
  | "class"
  | "difficulty"
  | "kills"
  | "required"
  | "progress"
  | "remaining"
  | "charm"
  | "efficiency"
  | "next_reward";

type SortDirection = "asc" | "desc";

type SortState = {
  key: SortKey;
  direction: SortDirection;
};

type ViewMode = "catalog" | "classes";
type TrackerMode = "bestiary" | "bosstiary";

type ClassProgress = {
  name: string;
  total: number;
  completed: number;
  inProgress: number;
  notStarted: number;
  charmEarned: number;
  charmTotal: number;
  killsEarned: number;
  killsTotal: number;
  averageProgress: number;
  stageEarned: number;
  stageTotal: number;
};

async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const token = await accessToken();
  const data = await requestJson<T>(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options?.headers,
    },
  });

  const completionPayload=(data as {completion_rewards?:unknown}|null)?.completion_rewards;
  if(Array.isArray(completionPayload)&&completionPayload.length&&token===await accessToken()) publishCompletionRewards(path, options?.method, data);
  const readOnlyHunt = /^\/characters\/\d+\/hunt-analyser\/(?:preview|impact|imports\/\d+\/transfer\/preview)(?:\?|$)/.test(path);
  if (token && options?.method && !["GET", "HEAD"].includes(options.method.toUpperCase()) && !readOnlyHunt) window.dispatchEvent(new Event("tracker:progress-saved"));
  return data;
}

function formatNumber(value: number): string {
  return new Intl.NumberFormat("pt-BR").format(value);
}

function formatDateTime(value: string): string {
  return new Intl.DateTimeFormat("pt-BR", {
    dateStyle: "short",
    timeStyle: "short",
  }).format(new Date(value));
}

function formatDuration(seconds: number): string {
  if (!seconds || seconds <= 0) {
    return "Tempo -";
  }
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const paddedMinutes = String(minutes).padStart(2, "0");
  return `${hours}:${paddedMinutes}h`;
}

function exportFileName(characterName: string, exportedAt: string): string {
  const safeCharacter = characterName
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/gi, "-")
    .replace(/^-+|-+$/g, "")
    .toLowerCase();
  const safeTimestamp = exportedAt.replace(/[:.]/g, "-");
  return `${safeCharacter || "personagem"}-bestiary-${safeTimestamp}.json`;
}

function killsPerHour(value: number, durationSeconds: number): number | null {
  if (!durationSeconds || durationSeconds <= 0) {
    return null;
  }
  return Math.round((value * 3600) / durationSeconds);
}

function normalizeCreatureName(value: string): string {
  return value.trim().toLowerCase().replace(/\s+/g, " ");
}

function parseSortValue(value: string): SortState {
  const [rawKey, rawDirection] = value.split(":");
  return {
    key: (rawKey || "remaining") as SortKey,
    direction: rawDirection === "desc" ? "desc" : "asc",
  };
}

function compareRows(a: BestiaryItem, b: BestiaryItem, sort: SortState): number {
  const direction = sort.direction === "asc" ? 1 : -1;
  const aValue = sortValue(a, sort.key);
  const bValue = sortValue(b, sort.key);

  if (typeof aValue === "string" && typeof bValue === "string") {
    const result = aValue.localeCompare(bValue, "pt-BR", { sensitivity: "base" });
    return result * direction || a.name.localeCompare(b.name, "pt-BR");
  }

  const numericResult = Number(aValue) - Number(bValue);
  return numericResult * direction || a.name.localeCompare(b.name, "pt-BR");
}

function sortValue(row: BestiaryItem, key: SortKey): string | number {
  if (key === "name") return row.name;
  if (key === "class") return row.bestiary_class ?? "";
  if (key === "difficulty") return row.difficulty ?? "";
  if (key === "kills") return row.kills;
  if (key === "required") return row.kills_required;
  if (key === "progress") return row.progress_percent;
  if (key === "remaining") return row.remaining_kills;
  if (key === "charm") return row.charm_points;
  if (key === "efficiency") return row.charm_points ? row.remaining_kills / row.charm_points : Number.POSITIVE_INFINITY;
  if (row.completed) return 2;
  if (row.kills > 0) return 1;
  return 0;
}

function compareBossRows(a: BosstiaryItem, b: BosstiaryItem, sort: SortState): number {
  if(sort.key === "next_reward") return compareNextBossReward(a,b);
  const direction = sort.direction === "asc" ? 1 : -1;
  const aValue = bossSortValue(a, sort.key);
  const bValue = bossSortValue(b, sort.key);

  if (typeof aValue === "string" && typeof bValue === "string") {
    const result = aValue.localeCompare(bValue, "pt-BR", { sensitivity: "base" });
    return result * direction || a.name.localeCompare(b.name, "pt-BR");
  }

  const numericResult = Number(aValue) - Number(bValue);
  return numericResult * direction || a.name.localeCompare(b.name, "pt-BR");
}

function bossSortValue(row: BosstiaryItem, key: SortKey): string | number {
  if (key === "name") return row.name;
  if (key === "class" || key === "difficulty") return row.category;
  if (key === "kills") return row.kills;
  if (key === "required") return row.kills_required;
  if (key === "progress") return row.progress_percent;
  if (key === "remaining") return row.remaining_kills;
  if (key === "charm") return row.boss_points_total;
  if (key === "efficiency") return row.boss_points_total ? row.remaining_kills / row.boss_points_total : Number.POSITIVE_INFINITY;
  if (row.completed) return 2;
  if (row.kills > 0) return 1;
  return 0;
}

function completionPercent(completed: number, total: number): number {
  return total > 0 ? Math.round((completed / total) * 10000) / 100 : 0;
}

function averageProgress(rows: BestiaryItem[]): number {
  if (rows.length === 0) return 0;
  return Math.round((rows.reduce((sum, row) => sum + row.progress_percent, 0) / rows.length) * 100) / 100;
}

function cappedKills(row: BestiaryItem): number {
  return Math.min(Math.max(row.kills, 0), Math.max(row.kills_required, 0));
}

function echoWardenPoints(item: { difficulty?: string | null }): number {
  return ({ harmless: 1, trivial: 2, easy: 5, medium: 10, hard: 15, challenging: 30 } as Record<string, number>)[item.difficulty?.trim().toLowerCase() ?? ""] ?? 0;
}

function killProgressPercent(earned: number, total: number): number {
  return total > 0 ? Math.round((earned / total) * 10000) / 100 : 0;
}

function stageProgress(row: BestiaryItem): { earned: number; total: number } {
  const stages = stagesFor(row);
  return {
    earned: stages.filter((stage) => row.kills >= stage).length,
    total: stages.length,
  };
}

function bossStagesFor(item: Pick<BosstiaryItem, "stage_1_kills" | "stage_2_kills" | "stage_3_kills">): number[] {
  return [item.stage_1_kills, item.stage_2_kills, item.stage_3_kills].filter((value) => value > 0);
}

function App() {
  const online = useOnline();
  const isAdmin = useAdmin();
  const [collectorMonitorOpen,setCollectorMonitorOpen]=useState(false);
  const [commandsOpen,setCommandsOpen]=useState(false);
  const [characters, setCharacters] = useState<Character[]>([]);
  const [selectedCharacterId, setSelectedCharacterId] = useState<number | null>(null);
  const selectedCharacterRef = useRef<number | null>(null);
  const [dashboard, setDashboard] = useState<Dashboard | null>(null);
  const [dailyKills, setDailyKills] = useState<number | null>(null);
  const [dailyKillsError, setDailyKillsError] = useState(false);
  const [dailyKillsOpen, setDailyKillsOpen] = useState(false);
  const [bossDashboard, setBossDashboard] = useState<BosstiaryDashboard | null>(null);
  const [bestiary, setBestiary] = useState<BestiaryItem[]>([]);
  const [creatures, setCreatures] = useState<Creature[]>([]);
  const [bosses, setBosses] = useState<Boss[]>([]);
  const [bosstiary, setBosstiary] = useState<BosstiaryItem[]>([]);
  const [trackerMode, setTrackerMode] = useState<TrackerMode>("bestiary");
  const [homeOpen, setHomeOpen] = useState(true);
  const[journeyOpen,setJourneyOpen]=useState(false);
  const[firstGoalHint,setFirstGoalHint]=useState(false);
  const[firstStepsPreview,setFirstStepsPreview]=useState(false);
  useEffect(()=>setFirstGoalHint(false),[selectedCharacterId]);
  const[communityCosmetic,setCommunityCosmetic]=useState<string|undefined>();
  const [communityRevision,setCommunityRevision]=useState(0);
  const [communityOpen,setCommunityOpen]=useState(()=>window.location.hash.startsWith('#community'));
  const [communityProfileId,setCommunityProfileId]=useState<number|undefined>(()=>{const match=window.location.hash.match(/^#community\/character\/(\d+)$/);return match?Number(match[1]):undefined});
  useEffect(()=>{
    const open=(event:Event)=>{const detail=(event as CustomEvent<{profileId?:number;cosmeticId?:string}>).detail;showWorkspacePage('profiles');setCommunityCosmetic(detail?.cosmeticId);setCommunityProfileId(detail?.profileId);setCommunityRevision(v=>v+1);setCommunityOpen(true);setMobileMenuOpen(false);window.location.hash=detail?.profileId?`community/character/${detail.profileId}`:'community'};
    const hash=()=>{if(window.location.hash.startsWith('#community')){const match=window.location.hash.match(/^#community\/character\/(\d+)$/);setCommunityProfileId(match?Number(match[1]):undefined);setCommunityOpen(true)}else if(!window.location.hash.startsWith('#/'))setCommunityOpen(false)};
    const close=()=>{setCommunityOpen(false)};
    window.addEventListener('tracker:open-community',open);window.addEventListener('hashchange',hash);
    for(const event of ['tracker:open-preferences','tracker:open-map','tracker:open-quests','tracker:open-market'])window.addEventListener(event,close);
    return()=>{window.removeEventListener('tracker:open-community',open);window.removeEventListener('hashchange',hash);for(const event of ['tracker:open-preferences','tracker:open-map','tracker:open-quests','tracker:open-market'])window.removeEventListener(event,close)};
  },[]);
  const [dashboardSection, setDashboardSection] = useState<"summary" | "progress" | "objectives" | "bosses" | "today" | "worldboard">("summary");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [preferencesOpen, setPreferencesOpen] = useState(false);
  const [faqOpen, setFaqOpen] = useState(false);
  const [worldMapOpen,setWorldMapOpen]=useState(()=>window.location.hash.startsWith("#map="));
  const [mapFocus,setMapFocus]=useState<MapFocus>({});
  useEffect(()=>{const open=(event:Event)=>{showWorkspacePage('world-map');setMapFocus((event as CustomEvent<MapFocus>).detail??{});setPlannerTarget(null);setObjectivesOpen(false);setBossDetailTarget(null);setMobileMenuOpen(false)};window.addEventListener("tracker:open-map",open);return()=>window.removeEventListener("tracker:open-map",open)},[]);
  const [questsOpen,setQuestsOpen]=useState(false),[questFocus,setQuestFocus]=useState<string|undefined>(),[questCategory,setQuestCategory]=useState('all');
  useEffect(()=>{const open=(event:Event)=>{const detail=(event as CustomEvent<{questSlug?:string;category?:string;characterId?:number}>).detail;if(detail?.characterId){if(!characters.some(c=>c.id===detail.characterId))return;selectCharacter(detail.characterId)}showWorkspacePage('quests');setQuestFocus(detail?.questSlug);setQuestCategory(detail?.category??'hunts');setMobileMenuOpen(false);setPlannerTarget(null);setBossDetailTarget(null);setObjectivesOpen(false)};window.addEventListener('tracker:open-quests',open);return()=>window.removeEventListener('tracker:open-quests',open)},[characters]);
  useEffect(() => {const open=()=>{showWorkspacePage('preferences');setMobileMenuOpen(false)};window.addEventListener('tracker:open-preferences',open);return()=>window.removeEventListener('tracker:open-preferences',open)},[]);
  const mobileMenuTrigger = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!mobileMenuOpen) return;
    const media = window.matchMedia('(max-width:1050px)');
    if (!media.matches) return;
    const drawer = document.getElementById('tracker-sidebar');
    const workspace = document.querySelector<HTMLElement>('.workspace');
    const overflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    if (workspace) workspace.inert = true;
    const frame = requestAnimationFrame(() => drawer?.querySelector<HTMLButtonElement>('.mobile-nav-close')?.focus());
    const key = (event: KeyboardEvent) => {
      if (event.key === 'Escape') { event.preventDefault(); setMobileMenuOpen(false); }
      if (event.key !== 'Tab') return;
      const focusable = Array.from(drawer?.querySelectorAll<HTMLElement>('button:not(:disabled),input:not(:disabled),select:not(:disabled),a[href]') ?? []).filter(node => node.getClientRects().length);
      const first = focusable[0], last = focusable[focusable.length-1];
      if (event.shiftKey && document.activeElement === first) {event.preventDefault();last?.focus();}
      else if (!event.shiftKey && document.activeElement === last) {event.preventDefault();first?.focus();}
    };
    const resize = () => { if (!media.matches) setMobileMenuOpen(false); };
    window.addEventListener('keydown',key); media.addEventListener('change',resize);
    return () => {cancelAnimationFrame(frame);document.body.style.overflow=overflow;if(workspace)workspace.inert=false;window.removeEventListener('keydown',key);media.removeEventListener('change',resize);mobileMenuTrigger.current?.focus();};
  }, [mobileMenuOpen]);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(() => localStorage.getItem("tracker:sidebar-collapsed") === "true");
  const [query, setQuery] = useState("");
  const [bossQuery, setBossQuery] = useState("");
  const [status, setStatus] = useState("all");
  const [bossStatus, setBossStatus] = useState("all");
  const [classFilter, setClassFilter] = useState("all");
  const [bossAppearanceFilter, setBossAppearanceFilter] = useState("all");
  const [bossCategoryFilter, setBossCategoryFilter] = useState("all");
  const [difficultyFilter, setDifficultyFilter] = useState("all");
  const [eventOnly, setEventOnly] = useState(false);
  const [echoOnly, setEchoOnly] = useState(false);
  const [animusFilter, setAnimusFilter] = useState("all");
  const [sortState, setSortState] = useState<SortState>({ key: "remaining", direction: "asc" });
  const [bossSortState, setBossSortState] = useState<SortState>({ key: "remaining", direction: "asc" });
  const [page, setPage] = useState(1);
  const [bossPage, setBossPage] = useState(1);
  const [bossPlanReset,setBossPlanReset]=useState(0);
  const [pageSize, setPageSize] = useState(25);
  const [bossPageSize, setBossPageSize] = useState(25);
  const [viewMode, setViewMode] = useState<ViewMode>("catalog");
  const [priorityOpen, setPriorityOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [syncingBosses, setSyncingBosses] = useState(false);
  const [toast, setToast] = useState<Toast | null>(null);
  const [bountyInitialTab,setBountyInitialTab]=useState("ranking");
  const [planningTool,setPlanningTool]=useState<"bounties"|"blessings"|"charms"|"letters"|null>(null);
  const [exportLoading,setExportLoading]=useState(false);
  const exportRequest=useRef(0);
  const [exportData, setExportData] = useState<{ text: string; fileName: string } | null>(null);
  const [manualTarget, setManualTarget] = useState<BestiaryItem | null>(null);
  const [bossDetailTarget, setBossDetailTarget] = useState<BosstiaryItem | null>(null);
  const [bossObjectiveIds, setBossObjectiveIds] = useState<Set<number>>(new Set());
  const [bossObjectiveBusy, setBossObjectiveBusy] = useState<number | null>(null);
  const bossObjectiveLock = useRef(false);
  const [bossManualTarget, setBossManualTarget] = useState<BosstiaryItem | null>(null);
  const [plannerTarget, setPlannerTarget] = useState<BestiaryItem | null>(null);
  const [huntOpen, setHuntOpen] = useState(false);
  const [liveOpen,setLiveOpen]=useState(false);
  const [huntDraft,setHuntDraft]=useState('');
  useEffect(()=>{
    const params=new URLSearchParams(window.location.search);
    if(params.get('monitor')!=='1'||!characters.length)return;
    const target=Number(params.get('monitor_character'));
    if(target&&characters.some(c=>c.id===target))setSelectedCharacterId(target);
    setLiveOpen(true);params.delete('monitor');params.delete('monitor_character');
    window.history.replaceState({},'',window.location.pathname+(params.size?'?'+params.toString():'')+window.location.hash);
  },[characters]);
  const quickHuntEntry = useRef(false);
  const [bazaarOpen, setBazaarOpen] = useState(false);
  const [historyOpen, setHistoryOpen] = useState(false);
  const [historyFocus,setHistoryFocus]=useState<HuntHistoryFocus|null>(null);
  useEffect(()=>{
    const open=(event:Event)=>{
      const focus=readHuntHistoryFocus((event as CustomEvent).detail,selectedCharacterId);
      if(!focus)return;
      navigateMenu('hunt-history');setHistoryFocus(focus);
      window.history.replaceState({...window.history.state,huntHistoryFocus:focus},'');
    };
    window.addEventListener('tracker:open-hunt-history',open);
    return()=>window.removeEventListener('tracker:open-hunt-history',open);
  },[selectedCharacterId]);
  const [historyRevision, setHistoryRevision] = useState(0);
  const [changesOpen, setChangesOpen] = useState(false);
  const [objectivesOpen, setObjectivesOpen] = useState(false);
  const [objectiveInitialTab, setObjectiveInitialTab] = useState<"recommendations" | "creatures" | "weekly">("recommendations");
  const [weeklyNavigationPending, setWeeklyNavigationPending] = useState(false);
  useEffect(() => {
    const openWeekly = () => setWeeklyNavigationPending(true);
    window.addEventListener("tracker:open-weekly-tasks", openWeekly);
    return () => window.removeEventListener("tracker:open-weekly-tasks", openWeekly);
  }, []);
  useEffect(() => {
    if (weeklyNavigationPending && selectedCharacterId) {
      setObjectiveInitialTab("weekly"); setObjectivesOpen(true); setWeeklyNavigationPending(false);
    }
  }, [weeklyNavigationPending, selectedCharacterId]);

  const [favoriteIds, setFavoriteIds] = useState<Set<number>>(new Set());
  const [favoritesReady, setFavoritesReady] = useState(false);
  const [favoriteBusy, setFavoriteBusy] = useState<number | null>(null);
  const [favoriteVersion, setFavoriteVersion] = useState(0);
  const [lootTrackerOpen, setLootTrackerOpen] = useState(false);
  const [pawFurOpen, setPawFurOpen] = useState(false);
  const [imbuementsOpen, setImbuementsOpen] = useState(false);
  const [staminaOpen, setStaminaOpen] = useState(false);
  useEffect(()=>{const open=()=>setStaminaOpen(true);window.addEventListener('tracker:open-character-stamina',open);return()=>window.removeEventListener('tracker:open-character-stamina',open)},[]);
  useEffect(()=>{const params=new URLSearchParams(window.location.search);if(params.get('stamina')!=='1'||!characters.length)return;const id=Number(params.get('stamina_character'));if(id&&characters.some(c=>c.id===id))setSelectedCharacterId(id);setStaminaOpen(true);params.delete('stamina');params.delete('stamina_character');window.history.replaceState({},'',window.location.pathname+(params.size?'?'+params.toString():'')+window.location.hash)},[characters]);
  const [partyShareOpen, setPartyShareOpen] = useState(false);
  const [characterManagerOpen, setCharacterManagerOpen] = useState(false);
  const [equipmentOpen,setEquipmentOpen]=useState(false);
  const[equipmentFocus,setEquipmentFocus]=useState<string|undefined>();
  const [itemCatalogOpen,setItemCatalogOpen]=useState(false);
  const [marketOpen,setMarketOpen]=useState(false);
  const [marketAsset,setMarketAsset]=useState<string|undefined>();
  useEffect(()=>{const open=(event:Event)=>{showWorkspacePage('market');setMarketAsset((event as CustomEvent<{name?:string}>).detail?.name);setLootTrackerOpen(false);setEquipmentOpen(false);setPlannerTarget(null);setBossDetailTarget(null);setMobileMenuOpen(false);setMarketOpen(true)};window.addEventListener('tracker:open-market',open);return()=>window.removeEventListener('tracker:open-market',open)},[]);
  const [catalogueItem,setCatalogueItem]=useState<string|undefined>();
  useEffect(()=>{const open=(event:Event)=>{showWorkspacePage('item-catalog');setCatalogueItem((event as CustomEvent<{name?:string}>).detail?.name);setLootTrackerOpen(false);setEquipmentOpen(false);setPlannerTarget(null);setBossDetailTarget(null);setMobileMenuOpen(false);setItemCatalogOpen(true)};window.addEventListener('tracker:open-item-catalog',open);return()=>window.removeEventListener('tracker:open-item-catalog',open)},[]);

  const selectedCharacter = characters.find((item) => item.id === selectedCharacterId) ?? null;

  function openCreatureDetails(item: BestiaryItem) {
    setPlannerTarget(item);
  }

  function selectCharacter(id: number | null) {
    if (selectedCharacterRef.current === id) return;
    selectedCharacterRef.current = id;
    setSelectedCharacterId(id);
    setDashboard(null); setBestiary([]); setBossDashboard(null); setBosstiary([]);setHistoryFocus(null);
    setBossDetailTarget(null); setBossObjectiveIds(new Set()); setBossObjectiveBusy(null); bossObjectiveLock.current = false;
    setManualTarget(null); setBossManualTarget(null); setPlannerTarget(null);
    setLiveOpen(false);setHuntDraft("");
    setHuntOpen(false); setHistoryOpen(false); setLootTrackerOpen(false); setPawFurOpen(false);
    setPlanningTool(null); exportRequest.current++; setExportLoading(false);
    setDailyKillsOpen(false); setBazaarOpen(false); setPriorityOpen(false); setExportData(null);
    setChangesOpen(false); setImbuementsOpen(false); setPartyShareOpen(false);
    setObjectivesOpen(false); setFavoriteIds(new Set()); setFavoritesReady(false); setFavoriteBusy(null);
  }

  async function loadFavoriteIds(characterId: number) {
    const [result, bossResult] = await Promise.all([
      api<{ creature_ids: number[] }>(`/characters/${characterId}/hunt-objectives/ids`),
      api<{ boss_ids: number[] }>(`/characters/${characterId}/boss-objectives`),
    ]);
    if (selectedCharacterRef.current !== characterId) return;
    setBossObjectiveIds(new Set(bossResult.boss_ids));
    setFavoriteIds(new Set(result.creature_ids)); setFavoritesReady(true); setFavoriteVersion(value => value + 1);
  }

  async function toggleObjective(item: BestiaryItem) {
    const id = selectedCharacterRef.current;
    if (!id || !favoritesReady || favoriteBusy !== null) return;
    const saved = favoriteIds.has(item.creature_id);
    setFavoriteBusy(item.creature_id);
    try {
      await api(`/characters/${id}/hunt-objectives/${item.creature_id}`, { method: saved ? "DELETE" : "PUT" });
      if (selectedCharacterRef.current !== id) return;
      setFavoriteIds(current => { const next = new Set(current); if (saved) next.delete(item.creature_id); else next.add(item.creature_id); return next; });
      setFavoriteVersion(value => value + 1);
      setToast({ tone: "ok", message: saved ? `${item.name} removido dos objetivos` : `${item.name} adicionado aos objetivos` });
    } catch (error) { if (selectedCharacterRef.current === id) setToast({ tone: "error", message: error instanceof Error ? error.message : "Não foi possível salvar o objetivo" }); }
    finally { if (selectedCharacterRef.current === id) setFavoriteBusy(null); }
  }

  async function toggleBossObjective(item: BosstiaryItem) {
    const id = selectedCharacterRef.current;
    if (!id || !favoritesReady || bossObjectiveLock.current) return;
    const saved = bossObjectiveIds.has(item.boss_id);
    bossObjectiveLock.current = true; setBossObjectiveBusy(item.boss_id);
    try {
      await api(`/characters/${id}/boss-objectives/${item.boss_id}`, { method: saved ? "DELETE" : "PUT" });
      if (selectedCharacterRef.current !== id) return;
      setBossObjectiveIds(current => { const next = new Set(current); if (saved) next.delete(item.boss_id); else next.add(item.boss_id); return next; });
      setToast({ tone: "ok", message: saved ? `${item.name} removido dos objetivos` : `${item.name} adicionado aos objetivos` });
    } catch (error) { if (selectedCharacterRef.current === id) setToast({ tone: "error", message: error instanceof Error ? error.message : "Não foi possível salvar o objetivo" }); }
    finally { if (selectedCharacterRef.current === id) { bossObjectiveLock.current = false; setBossObjectiveBusy(null); } }
  }

  useEffect(()=>{const changed=()=>{void loadCharacters().catch(()=>{})};window.addEventListener('tracker:cosmetics-changed',changed);return()=>window.removeEventListener('tracker:cosmetics-changed',changed)},[]);
  useEffect(()=>{const refresh=()=>{void refreshAll(selectedCharacterRef.current)};window.addEventListener('tracker:refresh-data',refresh);return()=>window.removeEventListener('tracker:refresh-data',refresh)},[]);
  async function loadCharacters() {
    const rows = await api<Character[]>("/characters");
    setCharacters(rows);
    if (!rows.some(row => row.id === selectedCharacterRef.current)) {
      selectCharacter(rows.find(row => row.is_main)?.id ?? rows[0]?.id ?? null);
    }
  }

  async function loadCreatures() {
    const rows = await api<Creature[]>("/creatures");
    setCreatures(rows);
  }

  async function loadBosses() {
    const rows = await api<Boss[]>("/bosses");
    setBosses(rows);
  }

  useEffect(()=>{
    const changed=(event:Event)=>{
      const value=(event as CustomEvent<LevelSync>).detail;
      setCharacters(items=>items.map(c=>c.id===value.character_id&&c.name===value.name?{...c,level:value.level}:c));
    };
    window.addEventListener(levelSyncEvent,changed);
    return()=>window.removeEventListener(levelSyncEvent,changed);
  },[]);

  useEffect(()=>{
    const refresh=()=>{if(selectedCharacterId&&!document.hidden)void syncCharacterLevel(api,selectedCharacterId).catch(()=>{})};
    refresh();
    document.addEventListener('visibilitychange',refresh);
    return()=>document.removeEventListener('visibilitychange',refresh);
  },[selectedCharacterId]);

  async function loadCharacterData(characterId: number) {
    const [dashboardPayload, bestiaryPayload, bossDashboardPayload, bosstiaryPayload] = await Promise.all([
      api<Dashboard>(`/characters/${characterId}/bestiary/dashboard`),
      api<{ items: BestiaryItem[] }>(`/characters/${characterId}/bestiary`),
      api<BosstiaryDashboard>(`/characters/${characterId}/bosstiary/dashboard`),
      api<{ items: BosstiaryItem[] }>(`/characters/${characterId}/bosstiary`),
    ]);
    if (selectedCharacterRef.current !== characterId) return;
    setDashboard(dashboardPayload);
    setBestiary(bestiaryPayload.items);
    setBossDashboard(bossDashboardPayload);
    setBosstiary(bosstiaryPayload.items);
  }

  async function refreshAll(characterId = selectedCharacterId) {
    setLoading(true);
    try {
      await Promise.all([loadCharacters(), loadCreatures(), loadBosses()]);
      if (characterId) {
        await Promise.all([loadCharacterData(characterId), loadFavoriteIds(characterId)]);
      }
    } catch (error) {
      setToast({ tone: "error", message: error instanceof Error ? error.message : "Falha ao carregar dados" });
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void refreshAll();
  }, []);

  useEffect(() => {
    const imported = () => { void refreshAll(selectedCharacterRef.current); };
    window.addEventListener("tracker:characters-changed", imported);
    return () => window.removeEventListener("tracker:characters-changed", imported);
  }, []);

  useEffect(() => {
    let cancelled = false;
    setDailyKills(null);
    setDailyKillsError(false);
    if (selectedCharacterId) {
      const now = new Date();
      const day = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
      const tz = Intl.DateTimeFormat().resolvedOptions().timeZone;
      void api<{ significant_kills: number }>(`/characters/${selectedCharacterId}/hunt-analyser/daily-kills?day=${day}&tz=${encodeURIComponent(tz)}`).then(result => {
        if (cancelled) return;
        setDailyKills(result.significant_kills);
      }).catch(() => { if (!cancelled) setDailyKillsError(true); });
    }
    return () => { cancelled = true; };
  }, [selectedCharacterId, dashboard]);

  useEffect(() => {
    if (selectedCharacterId) {
      void Promise.all([loadCharacterData(selectedCharacterId), loadFavoriteIds(selectedCharacterId)]).catch((error) => {
        setToast({ tone: "error", message: error instanceof Error ? error.message : "Falha ao carregar personagem" });
      });
    } else {
      setDashboard(null);
      setBestiary([]);
      setBossDashboard(null);
      setBosstiary([]);
    }
  }, [selectedCharacterId]);

  const bestiaryById = useMemo(() => {
    return new Map(bestiary.map((item) => [item.creature_id, item]));
  }, [bestiary]);

  const allBestiaryRows = useMemo(() => {
    return creatures.map((creature) => {
      const progress = bestiaryById.get(creature.id);
      return (
        progress ?? {
          creature_id: creature.id,
          name: creature.name,
          bestiary_class: creature.bestiary_class,
          difficulty: creature.difficulty,
          image_url: creature.image_url,
          kills: 0,
          kills_required: creature.kills_required,
          stage_1_kills: creature.stage_1_kills,
          stage_2_kills: creature.stage_2_kills,
          stage_3_kills: creature.stage_3_kills || creature.kills_required,
          current_stage: 0,
          remaining_kills: creature.kills_required,
          progress_percent: 0,
          charm_points: creature.charm_points,
          base_charm_points_earned: 0,
          echo_warden_completed: false,
          echo_warden_charm_points: echoWardenPoints(creature),
          echo_warden_charm_points_earned: 0,
          total_charm_points_earned: 0,
          completed: false,
        }
      );
    });
  }, [bestiaryById, creatures]);

  const classProgressRows = useMemo(() => {
    const grouped = new Map<string, BestiaryItem[]>();
    for (const row of allBestiaryRows) {
      const key = row.bestiary_class || "Sem classe";
      grouped.set(key, [...(grouped.get(key) ?? []), row]);
    }

    return Array.from(grouped.entries())
      .map(([name, rows]) => {
        const completed = rows.filter((row) => row.completed).length;
        const inProgress = rows.filter((row) => row.kills > 0 && !row.completed).length;
        const stageTotals = rows.reduce(
          (acc, row) => {
            const progress = stageProgress(row);
            acc.earned += progress.earned;
            acc.total += progress.total;
            return acc;
          },
          { earned: 0, total: 0 },
        );
        return {
          name,
          total: rows.length,
          completed,
          inProgress,
          notStarted: rows.filter((row) => row.kills === 0).length,
          charmEarned: rows.reduce((sum, row) => sum + (row.base_charm_points_earned ?? 0), 0),
          charmTotal: rows.reduce((sum, row) => sum + row.charm_points, 0),
          killsEarned: rows.reduce((sum, row) => sum + cappedKills(row), 0),
          killsTotal: rows.reduce((sum, row) => sum + Math.max(row.kills_required, 0), 0),
          averageProgress: averageProgress(rows),
          stageEarned: stageTotals.earned,
          stageTotal: stageTotals.total,
        };
      })
      .sort((a, b) => b.averageProgress - a.averageProgress || a.name.localeCompare(b.name, "pt-BR"));
  }, [allBestiaryRows]);

  const overallProgress = useMemo(() => {
    const completed = allBestiaryRows.filter((row) => row.completed).length;
    const inProgress = allBestiaryRows.filter((row) => row.kills > 0 && !row.completed).length;
    const stageTotals = allBestiaryRows.reduce(
      (acc, row) => {
        const progress = stageProgress(row);
        acc.earned += progress.earned;
        acc.total += progress.total;
        return acc;
      },
      { earned: 0, total: 0 },
    );
    return {
      total: allBestiaryRows.length,
      completed,
      inProgress,
      notStarted: allBestiaryRows.filter((row) => row.kills === 0).length,
      charmEarned: allBestiaryRows.reduce((sum, row) => sum + (row.base_charm_points_earned ?? 0), 0),
      charmTotal: allBestiaryRows.reduce((sum, row) => sum + row.charm_points, 0),
      killsEarned: allBestiaryRows.reduce((sum, row) => sum + cappedKills(row), 0),
      killsTotal: allBestiaryRows.reduce((sum, row) => sum + Math.max(row.kills_required, 0), 0),
      averageProgress: averageProgress(allBestiaryRows),
      stageEarned: stageTotals.earned,
      stageTotal: stageTotals.total,
    };
  }, [allBestiaryRows]);

  const catalogRows = useMemo(() => {
    return allBestiaryRows
      .filter((row) => {
        const matchesQuery = row.name.toLowerCase().includes(query.trim().toLowerCase());
        const matchesStatus =
          status === "all" ||
          (status === "completed" && row.completed) ||
          (status === "progress" && row.kills > 0 && !row.completed) ||
          (status === "not_started" && row.kills === 0);
        const matchesClass = classFilter === "all" || row.bestiary_class === classFilter;
        const matchesDifficulty = difficultyFilter === "all" || row.difficulty === difficultyFilter;
        const matchesEcho = !echoOnly || Boolean(row.echo_warden_completed);
        const matchesAnimus = animusFilter === "all" || (animusFilter === "done" ? Boolean(row.animus_mastery) : !row.animus_mastery);
        return matchesQuery && matchesStatus && matchesClass && matchesDifficulty && matchesEcho && matchesAnimus && (!eventOnly || Boolean(row.events?.length));
      })
      .sort((a, b) => compareRows(a, b, sortState));
  }, [allBestiaryRows, classFilter, difficultyFilter, echoOnly, eventOnly, animusFilter, query, sortState, status]);

  const allBosstiaryRows = useMemo(() => {
    if (bosstiary.length > 0) {
      return bosstiary;
    }
    return bosses.map((boss) => ({
      boss_id: boss.id,
      appearance_types: [] as string[],
      name: boss.name,
      category: boss.category,
      image_url: boss.image_url,
      kills: 0,
      kills_required: boss.stage_3_kills,
      stage_1_kills: boss.stage_1_kills,
      stage_2_kills: boss.stage_2_kills,
      stage_3_kills: boss.stage_3_kills,
      stage_1_points: boss.stage_1_points,
      stage_2_points: boss.stage_2_points,
      stage_3_points: boss.stage_3_points,
      current_stage: 0,
      remaining_kills: boss.stage_3_kills,
      progress_percent: 0,
      boss_points_earned: 0,
      boss_points_total: boss.stage_1_points + boss.stage_2_points + boss.stage_3_points,
      completed: false,
    }));
  }, [bosses, bosstiary]);

  const bosstiaryRows = useMemo(() => {
    return allBosstiaryRows
      .filter((row) => {
        const matchesQuery = row.name.toLowerCase().includes(bossQuery.trim().toLowerCase());
        const matchesStatus =
          bossStatus === "all" ||
          (bossStatus === "completed" && row.completed) ||
          (bossStatus === "progress" && row.kills > 0 && !row.completed) ||
          (bossStatus === "not_started" && row.kills === 0);
        const matchesCategory = bossCategoryFilter === "all" || row.category === bossCategoryFilter;
        return matchesQuery && matchesStatus && matchesCategory && matchesBossAppearance(row, bossAppearanceFilter);
      })
      .sort((a, b) => compareBossRows(a, b, bossSortState));
  }, [allBosstiaryRows, bossAppearanceFilter, bossCategoryFilter, bossQuery, bossSortState, bossStatus]);

  useEffect(() => {
    setPage(1);
  }, [classFilter, difficultyFilter, echoOnly, eventOnly, animusFilter, query, sortState, status, pageSize]);

  useEffect(() => {
    setBossPage(1);
  }, [bossAppearanceFilter, bossCategoryFilter, bossPageSize, bossQuery, bossSortState, bossStatus]);

  const totalPages = Math.max(Math.ceil(catalogRows.length / pageSize), 1);
  const currentPage = Math.min(page, totalPages);
  const pageRows = catalogRows.slice((currentPage - 1) * pageSize, currentPage * pageSize);

  const classes = useMemo(
    () => Array.from(new Set(creatures.map((item) => item.bestiary_class).filter(Boolean))).sort() as string[],
    [creatures],
  );

  const difficulties = useMemo(
    () => Array.from(new Set(creatures.map((item) => item.difficulty).filter(Boolean))).sort() as string[],
    [creatures],
  );

  const bossCategories = useMemo(
    () => Array.from(new Set(allBosstiaryRows.map((item) => item.category).filter(Boolean))).sort() as string[],
    [allBosstiaryRows],
  );

  function applyCharacterChange(updated: Character | null, deletedId?: number) {
    if (updated) {
      setCharacters(current => [...current.filter(row => row.id !== updated.id).map(row => updated.is_main ? { ...row, is_main: false } : row), updated]
        .sort((a, b) => a.name.localeCompare(b.name, "pt-BR")));
      if (selectedCharacterRef.current === null) selectCharacter(updated.id);
    } else {
      setCharacters(current => current.filter(row => row.id !== deletedId));
      if (selectedCharacterId === deletedId) {
        setDashboard(null);
        setBestiary([]);
        setBossDashboard(null);
        setBosstiary([]);
        selectCharacter(null);
      }
    }
    void loadCharacters().catch(error => setToast({ tone: "error", message: error instanceof Error ? error.message : "Falha ao atualizar personagens" }));
  }


  async function syncCatalog() {
    setSyncing(true);
    try {
      const result = await api<{ received: number; created: number; updated: number; skipped: number }>(
        "/admin/creatures/sync",
        { method: "POST" },
      );
      await refreshAll();
      setToast({
        tone: "ok",
        message: `Catálogo sincronizado: ${result.received} recebidas, ${result.created} novas, ${result.updated} atualizadas`,
      });
    } catch (error) {
      setToast({ tone: "error", message: error instanceof Error ? error.message : "Falha ao sincronizar catálogo" });
    } finally {
      setSyncing(false);
    }
  }

  async function syncBossCatalog() {
    setSyncingBosses(true);
    try {
      const result = await api<{
        received: number;
        created: number;
        updated: number;
        categories: Record<string, number>;
      }>("/admin/bosses/sync", {
        method: "POST",
      });
      await Promise.all([loadBosses(), selectedCharacterId ? loadCharacterData(selectedCharacterId) : Promise.resolve()]);
      setToast({
        tone: "ok",
        message: `Bosstiary sincronizado: ${result.received} bosses (${result.categories.Bane ?? 0} Bane, ${result.categories.Archfoe ?? 0} Archfoe, ${result.categories.Nemesis ?? 0} Nemesis)`,
      });
    } catch (error) {
      setToast({ tone: "error", message: error instanceof Error ? error.message : "Falha ao sincronizar Bosstiary" });
    } finally {
      setSyncingBosses(false);
    }
  }

  async function afterProgressChange() {
    if (selectedCharacterId) {
      await loadCharacterData(selectedCharacterId);
    }
  }

  async function openExportDialog() {
    if (!selectedCharacter) return;
    const character=selectedCharacter,seq=++exportRequest.current;
    setExportLoading(true);
    try {
      const payload=await api<{exported_at:string}>(`/characters/${character.id}/technical-sheet`);
      if(seq===exportRequest.current&&selectedCharacterRef.current===character.id)setExportData({text:JSON.stringify(payload,null,2),fileName:exportFileName(character.name,payload.exported_at)});
    } catch(error) { if(seq===exportRequest.current)setToast({tone:"error",message:error instanceof Error?error.message:"Não foi possível exportar a ficha."}); }
    finally { if(seq===exportRequest.current)setExportLoading(false); }
  }

  function openJourneyItem(row:JourneyItem){
    if(!selectedCharacterId)return;
    if(row.action.kind==='quest'){window.dispatchEvent(new CustomEvent('tracker:open-quests',{detail:{questSlug:row.action.quest_slug,characterId:selectedCharacterId}}));return}
    if(row.action.kind==='cosmetic'){if(!online){setToast({tone:'error',message:'A coleção do perfil está disponível no serviço online.'});return}window.dispatchEvent(new CustomEvent('tracker:open-community',{detail:{profileId:selectedCharacterId,cosmeticId:row.action.reward_id}}));return}
    if(row.action.kind==='creature'){const item=allBestiaryRows.find(c=>c.creature_id===row.action.creature_id);if(item)openCreatureDetails(item);else navigateMenu('hunt-objectives');return}
    if(row.action.kind==='boss'){const item=bosstiary.find(c=>c.boss_id===row.action.boss_id);if(item)setBossDetailTarget(item);else navigateMenu('boss-objectives');return}
    if(row.action.kind==='weekly'){setObjectiveInitialTab('weekly');setObjectivesOpen(true)}
    else if(row.action.kind==='paw')setPawFurOpen(true);
    else if(row.action.kind==='equipment'){setEquipmentFocus(row.action.plan_id);setEquipmentOpen(true)}
  }

  const activeNavigation = communityOpen?"profiles":journeyOpen?"journey":collectorMonitorOpen?"collector-monitor":liveOpen?"live-hunt":planningTool ?? (marketOpen ? "market" : itemCatalogOpen ? "item-catalog" : worldMapOpen ? "world-map" : questsOpen ? "quests" : faqOpen ? "faq" : preferencesOpen ? "preferences" : historyOpen ? "hunt-history" : homeOpen ? ({summary:"dashboard",progress:"evolution",objectives:"hunt-objectives",bosses:"boss-objectives",today:"today",worldboard:"world-board"}[dashboardSection]) : trackerMode === "bosstiary" ? "bosstiary" : viewMode === "classes" ? "classes" : "bestiary");
  function showWorkspacePage(id:string) {
    if(id!=='bestiary')setFirstGoalHint(false);if(id!=='dashboard')setFirstStepsPreview(false);
    setJourneyOpen(id==='journey');setCommunityOpen(id==='profiles');
    
    setCollectorMonitorOpen(id==='collector-monitor');setItemCatalogOpen(id==='item-catalog');setMarketOpen(id==='market');setWorldMapOpen(id==='world-map');setQuestsOpen(id==='quests');setFaqOpen(id==='faq');setPreferencesOpen(id==='preferences');setHistoryOpen(id==='hunt-history');setPlanningTool(null);setLiveOpen(false);
  }
  function navigateMenu(id: string, fromHistory=false) {
    if(!fromHistory&&workspacePages.includes(id))setWorkspaceRoute({page:id});
    setMobileMenuOpen(false);
    if (['profiles','journey','collector-monitor','item-catalog','market','world-board','today','world-map','quests','faq','hunt-history','preferences','dashboard','evolution','hunt-objectives','boss-objectives','bestiary','classes','bosstiary'].includes(id)) showWorkspacePage(id);
    const communityEvent = {profiles:"tracker:open-community",ranking:"tracker:open-leaderboard",challenges:"tracker:open-challenges",achievements:"tracker:open-achievements",invites:"tracker:open-invites", "market-collectors":"tracker:open-market-collectors", "offline-import":"tracker:open-import"}[id];
    if (communityEvent) { window.dispatchEvent(new CustomEvent(communityEvent,{detail:{characterId:selectedCharacterId}}));return; }
    if (id === "journey") {setHomeOpen(false);}
    else if (id === "world-map") {setMapFocus({});setWorldMapOpen(true);}
    else if (id === "quests") {setQuestFocus(undefined);setQuestCategory("all");setQuestsOpen(true);if(!fromHistory)window.dispatchEvent(new CustomEvent('tracker:quest-route',{detail:{}}));}
    else if (id === "faq") {setFaqOpen(true);}
    else if (id === "preferences") {setPreferencesOpen(true);}
    else if (id === "world-board") {setDashboardSection("worldboard");setHomeOpen(true);}
    else if (id === "today") {setDashboardSection("today");setHomeOpen(true);}
    else if (id === "dashboard") {setDashboardSection("summary");setHomeOpen(true);}
    else if (id === "evolution") {setDashboardSection("progress");setHomeOpen(true);}
    else if (id === "hunt-objectives") {setDashboardSection("objectives");setHomeOpen(true);}
    else if (id === "boss-objectives") {setDashboardSection("bosses");setHomeOpen(true);}
    else if (id === "bestiary" || id === "classes") {setHomeOpen(false);setTrackerMode("bestiary");setViewMode(id === "classes" ? "classes" : "catalog");}
    else if (id === "bosstiary") {setHomeOpen(false);setTrackerMode("bosstiary");}
    else if (id === "live-hunt") setLiveOpen(true);
    else if (id === "hunt-import") setHuntOpen(true);
    else if (id === "hunt-history") {if(fromHistory)setHistoryFocus(readHuntHistoryFocus(window.history.state?.huntHistoryFocus,selectedCharacterId));else{setHistoryFocus(null);if(window.history.state?.huntHistoryFocus){const{huntHistoryFocus,...rest}=window.history.state;window.history.replaceState(rest,'')}}setPreferencesOpen(false);setHistoryOpen(true);}
    else if (id === "weekly") {setObjectiveInitialTab("weekly");setObjectivesOpen(true);}
    else if (id === "paw-fur") setPawFurOpen(true);
    else if (id === "loot") setLootTrackerOpen(true);
    else if (id === "imbuements") setImbuementsOpen(true);
    else if (id === "bounties" || id === "blessings" || id === "charms" || id === "letters") {setBountyInitialTab("ranking");setPlanningTool(id);}
    else if (id === "stamina") setStaminaOpen(true);
    else if (id === "party-share") setPartyShareOpen(true);
    else if (id === "bazaar") setBazaarOpen(true);
    else if (id === "market") {setMarketAsset(undefined);setMarketOpen(true);}
    else if (id === "item-catalog") {setCatalogueItem(undefined);setItemCatalogOpen(true);}
    else if (id === "equipment") {setEquipmentFocus(undefined);setEquipmentOpen(true);}
    else if (id === "characters") setCharacterManagerOpen(true);
    else if (id === "export") openExportDialog();
    else if (id === "changes") setChangesOpen(true);
    else if (id === "sync") void syncCatalog();
  }

  useEffect(()=>{const choose=()=>{navigateMenu('bestiary');setFirstGoalHint(true)};const dashboard=()=>navigateMenu('dashboard');const preview=()=>{navigateMenu('dashboard');setFirstStepsPreview(true)};window.addEventListener('tracker:preview-onboarding',preview);window.addEventListener('tracker:choose-first-goal',choose);window.addEventListener('tracker:open-onboarding-dashboard',dashboard);return()=>{window.removeEventListener('tracker:preview-onboarding',preview);window.removeEventListener('tracker:choose-first-goal',choose);window.removeEventListener('tracker:open-onboarding-dashboard',dashboard)}},[]);
  useEffect(()=>{const open=()=>navigateMenu('journey');window.addEventListener('tracker:open-journey',open);return()=>window.removeEventListener('tracker:open-journey',open)},[]);

  useEffect(()=>{
    const key=(event:KeyboardEvent)=>{if(event.defaultPrevented||editableTarget(event.target)||document.querySelector('dialog[open],[role="dialog"][aria-modal="true"]'))return;
      if((event.key.toLowerCase()==='k'&&(event.ctrlKey||event.metaKey)&&!event.altKey)||event.key==='/'&&!event.ctrlKey&&!event.metaKey&&!event.altKey){event.preventDefault();setCommandsOpen(true)}
      else if(!event.ctrlKey&&!event.metaKey&&!event.altKey&&event.key.toLowerCase()==='r'&&selectedCharacterId){event.preventDefault();setHuntOpen(true)}
      else if(event.key==='?'&&!event.ctrlKey&&!event.metaKey&&!event.altKey){event.preventDefault();navigateMenu('faq')}
    };
    const paste=(event:ClipboardEvent)=>{if(!selectedCharacterId||event.defaultPrevented||editableTarget(event.target)||document.querySelector('dialog[open],[role="dialog"][aria-modal="true"]'))return;const text=event.clipboardData?.getData('text/plain')??'';if(isHuntReport(text)){event.preventDefault();setHuntDraft(text);setHuntOpen(true)}};
    window.addEventListener('keydown',key);window.addEventListener('paste',paste);return()=>{window.removeEventListener('keydown',key);window.removeEventListener('paste',paste)};
  },[selectedCharacterId]);
  function chooseCommand(result:Command){setCommandsOpen(false);if(result.kind==='creature'){const row=allBestiaryRows.find(r=>String(r.creature_id)===result.id);if(row)openCreatureDetails(row)}else if(result.kind==='boss'){const row=allBosstiaryRows.find(r=>String(r.boss_id)===result.id);if(row)setBossDetailTarget(row)}else navigateMenu(result.id)}

  useWorkspaceHistory({page:activeNavigation,ready:!loading,onNavigate:route=>{
    if(!selectedCharacterId&&['journey','quests','market','hunt-history','evolution','hunt-objectives','boss-objectives','bounties','charms','live-hunt'].includes(route.page)){navigateMenu('dashboard',true);return 'dashboard'}
    if(route.page==='collector-monitor'&&!isAdmin){navigateMenu('dashboard',true);return 'dashboard'}
    if(['profiles','world-board'].includes(route.page)&&!online){navigateMenu('dashboard',true);return 'dashboard'}
    if(route.page==='profiles'){showWorkspacePage('profiles');setCommunityProfileId(route.profileId);setCommunityOpen(true);return}
    if(route.page==='world-map'){showWorkspacePage('world-map');setMapFocus({});return}
    navigateMenu(route.page,true);
    if(route.page==='quests'){setQuestFocus(route.questSlug);window.dispatchEvent(new CustomEvent('tracker:quest-route',{detail:{slug:route.questSlug}}))}
  }});

  return (
    <PageStateProvider scope={String(selectedCharacterId??0)}><QuestAccessProvider characterId={selectedCharacterId} request={api}><main className={`app-shell has-mobile-navigation ${sidebarCollapsed ? "sidebar-collapsed" : ""} ${selectedCharacter && activeNavigation!=="dashboard" ? "has-quick-hunt" : ""}`}>
      <a className="workspace-skip" href="#tracker-content" onClick={event=>{event.preventDefault();document.querySelector<HTMLElement>('.workspace-title')?.focus()}}>Ir para o conteúdo</a>
      {mobileMenuOpen && <button type="button" className="mobile-nav-backdrop" aria-label="Fechar navegação" onClick={() => setMobileMenuOpen(false)} />}
      <aside id="tracker-sidebar" role={mobileMenuOpen ? "dialog" : undefined} aria-modal={mobileMenuOpen || undefined} aria-label={mobileMenuOpen ? "Menu de navegação" : undefined} className={`sidebar ${mobileMenuOpen ? "mobile-open" : ""}`}>
        <div className="sidebar-header">
        <button type="button" className="icon-button mobile-nav-close" aria-label="Fechar menu de navegação" onClick={() => setMobileMenuOpen(false)}><X size={20}/></button>
        <div className="brand">
          <ShieldCheck size={28} />
          <div>
            <strong className="brand-name">Tibia Tracker</strong>
            <p>Sua jornada em números</p>
          </div>
        </div>
        <button className="sidebar-toggle" type="button" aria-label={sidebarCollapsed ? "Expandir menu" : "Recolher menu"} title={sidebarCollapsed ? "Expandir menu" : "Recolher menu"} aria-expanded={!sidebarCollapsed} aria-controls="tracker-tools"
          onClick={() => setSidebarCollapsed(value => { try { localStorage.setItem("tracker:sidebar-collapsed", String(!value)); } catch { /* keep the in-session preference */ } return !value; })}>
          {sidebarCollapsed ? <PanelLeftOpen size={19} /> : <PanelLeftClose size={19} />}
        </button>
        </div>





        <section id="tracker-tools" className={`panel action-panel ${mobileMenuOpen ? "mobile-tools-open" : ""}`}>
          <TrackerNavigation online={!!online} admin={!!isAdmin} hasCharacter={!!selectedCharacterId} active={activeNavigation} onNavigate={navigateMenu} collapsed={sidebarCollapsed} onExpand={() => {setSidebarCollapsed(false);try{localStorage.setItem("tracker:sidebar-collapsed","false")}catch{}}} syncing={syncing}/>

        </section>
      </aside>

        {commandsOpen&&<Dialog title="Buscar no tracker" className="command-dialog" initialFocus="#tracker-command-search" onClose={()=>setCommandsOpen(false)}><CommandPalette online={!!online} admin={!!isAdmin} characterName={selectedCharacter?.name} creatures={allBestiaryRows.map(r=>({id:String(r.creature_id),label:r.name}))} bosses={allBosstiaryRows.map(r=>({id:String(r.boss_id),label:r.name}))} onChoose={chooseCommand}/></Dialog>}
      {equipmentOpen && selectedCharacter && <Dialog title={`Equipamentos · ${selectedCharacter.name}`} onClose={()=>{setEquipmentOpen(false);setEquipmentFocus(undefined)}}><CharacterEquipment initialUpgradeId={equipmentFocus} key={selectedCharacter.id} equipment={selectedCharacter.equipment??{}} characterId={selectedCharacter.id} request={api} base={API_BASE} onSave={async equipment=>{const updated=await api<Character>(`/characters/${selectedCharacter.id}`,{method:"PATCH",body:JSON.stringify({equipment})});applyCharacterChange(updated)}}/></Dialog>}
        {characterManagerOpen && (
          <CharacterManager characters={characters} activeId={selectedCharacterId} onSelect={id => { selectCharacter(id); setCharacterManagerOpen(false); }} onChange={applyCharacterChange} onClose={() => setCharacterManagerOpen(false)} />
        )}

      <section className="workspace">
        <header className="topbar">
          <div className="topbar-leading"><button ref={mobileMenuTrigger} type="button" className="icon-button mobile-nav-toggle" aria-label="Abrir menu de navegação" aria-controls="tracker-tools" aria-expanded={mobileMenuOpen} onClick={() => setMobileMenuOpen(true)}><Menu size={22}/></button><div>
            <nav className="workspace-breadcrumb" aria-label="Localização"><button type="button" onClick={()=>navigateMenu('dashboard')}>Início</button>{pageNavigation(activeNavigation).group&&<><ChevronRight size={12}/><span>{pageNavigation(activeNavigation).group}</span></>}</nav>
            <h1 className="workspace-title" tabIndex={-1}>{pageNavigation(activeNavigation).title}</h1>
            {!communityOpen&&selectedCharacter&&<div className="workspace-character"><button type="button" className="character-profile-shortcut" aria-label={`Abrir perfil de ${selectedCharacter.name}`} title={online?'Ver perfil do personagem':'Gerenciar personagem'} onClick={()=>online?window.dispatchEvent(new CustomEvent('tracker:open-community',{detail:{profileId:selectedCharacter.id}})):setCharacterManagerOpen(true)}><VocationIcon vocation={selectedCharacter.vocation} size="sm"/><span>{selectedCharacter.name}</span>{selectedCharacter.is_main&&<Star size={11} fill="currentColor"/>}</button><small>{selectedCharacter.world}{selectedCharacter.level?` · Lv. ${selectedCharacter.level}`:''}</small></div>}

          </div>
          </div>
          <div className="topbar-actions"><button type="button" className="icon-button command-trigger" aria-label="Buscar no tracker" title="Buscar no tracker · Ctrl/Cmd+K" onClick={()=>setCommandsOpen(true)}><Search size={18}/></button><button type="button" className="character-switch-trigger" aria-label={selectedCharacter ? "Trocar personagem" : "Seus personagens"} title={selectedCharacter ? "Trocar personagem" : "Seus personagens"} onClick={() => setCharacterManagerOpen(true)}><ArrowLeftRight size={17} /><span>{selectedCharacter ? "Trocar personagem" : "Seus personagens"}</span>{selectedCharacter?.is_main && <Star size={13} fill="currentColor" />}<ChevronDown size={14} /></button>
          {!online&&<button type="button" className="icon-button workspace-refresh" onClick={() => void refreshAll()} title="Atualizar dados" aria-label="Atualizar dados">
            <RefreshCw size={18} className={loading ? "spin" : ""} />
          </button>}{online&&<div id="tracker-account-controls"/>}</div>
        </header>


        <RecoveryBoundary resetKey={`${activeNavigation}-${selectedCharacterId}`}><PageTransition route={activeNavigation}>
        {loading && !homeOpen && !historyOpen && <CreatureLoading label="Atualizando o catálogo…" />}
        {communityOpen&&online ? <div className="community-page"><React.Suspense fallback={<CreatureLoading label="Carregando perfis…"/>}><CommunityDirectory key={communityRevision} api={api} preferredId={selectedCharacterId??undefined} initialProfileId={communityProfileId} initialCosmeticId={communityCosmetic} onProfileRoute={id=>{const hash=id?`#community/character/${id}`:'#community';window.history.replaceState(null,'',hash)}}/></React.Suspense></div> : journeyOpen&&selectedCharacterId?<React.Suspense fallback={<CreatureLoading label="Carregando jornada…"/>}><MyJourney key={selectedCharacterId} characterId={selectedCharacterId} request={api} onOpen={openJourneyItem} onNavigate={navigateMenu}/></React.Suspense> : collectorMonitorOpen && isAdmin ? <CollectorMonitor request={api}/> : marketOpen && selectedCharacterId ? <MarketConsole admin={isAdmin} communityEnabled={!!online} characterName={selectedCharacter?.name} key={`${selectedCharacterId}-${marketAsset}`} characterId={selectedCharacterId} initialName={marketAsset} request={api} base={API_BASE} renderDialog={(title,content,close)=><Dialog title={title} onClose={close}>{content}</Dialog>}/> : itemCatalogOpen ? <ItemCatalog key={catalogueItem??"search"} initialName={catalogueItem} request={api} base={API_BASE} onClose={()=>setItemCatalogOpen(false)}/> : worldMapOpen ? <WorldMap request={api} targetVersion={favoriteVersion} progress={allBestiaryRows} characterId={selectedCharacterId} focus={mapFocus} onCreature={row=>{const item=allBestiaryRows.find(item=>item.creature_id===row.creature_id);if(item)openCreatureDetails(item)}}/> : questsOpen ? <QuestChecklist key={selectedCharacterId} focusQuest={questFocus} initialCategory={questCategory}/> : faqOpen ? <Faq online={!!online} hasCharacter={!!selectedCharacterId} onNavigate={navigateMenu}/> : preferencesOpen ? <Preferences online={!!online} request={api}/> : historyOpen && selectedCharacterId ? (
          <HuntHistoryPage key={`${selectedCharacterId}-${historyFocus?.characterId===selectedCharacterId?historyFocus.since+':'+historyFocus.until+':'+(historyFocus.spotSlug??''):'all'}`} characterId={selectedCharacterId} revision={historyRevision} onChanged={afterProgressChange} initialFocus={historyFocus?.characterId===selectedCharacterId?historyFocus:null} onBack={()=>{if(historyFocus?.returnTo==='dashboard'&&window.history.length>1)window.history.back();else navigateMenu(historyFocus?.returnTo==='dashboard'?'dashboard':'evolution')}}/>
        ) : homeOpen ? (
          <HomeDashboard firstStepsPreview={firstStepsPreview} onCloseFirstSteps={()=>setFirstStepsPreview(false)} onWorldBoardHelp={()=>navigateMenu("faq")} section={dashboardSection} onSection={section => {setDashboardSection(section);setHomeOpen(true);}} character={selectedCharacter} loading={loading || (!!selectedCharacterId && !dashboard)} overall={overallProgress}
            dashboard={dashboard} bossDashboard={bossDashboard} rows={allBestiaryRows}
            bossRows={bosstiary} bossObjectiveIds={bossObjectiveIds} onBossDetails={setBossDetailTarget}
            classes={classProgressRows}
            dailyKills={dailyKills} dailyError={dailyKillsError}
            onManage={() => setCharacterManagerOpen(true)} onHunt={() => setHuntOpen(true)}
            onImport={online ? () => window.dispatchEvent(new Event("tracker:open-import")) : undefined}
            onCompare={online ? () => window.dispatchEvent(new CustomEvent("tracker:open-community", { detail: { characterId: selectedCharacterId } })) : undefined}
            onHistory={() => navigateMenu("hunt-history")} onDaily={() => setDailyKillsOpen(true)}
            onChanges={() => setChangesOpen(true)}
            onObjectives={() => { setObjectiveInitialTab("recommendations"); setObjectivesOpen(true); }} favoriteVersion={favoriteVersion}
            onImbuements={() => setImbuementsOpen(true)} onStamina={() => setStaminaOpen(true)} onPlan={openCreatureDetails}
            onCatalog={() => { setHomeOpen(false); setTrackerMode("bestiary"); setViewMode("catalog"); }}
            onBosses={() => { setHomeOpen(false); setTrackerMode("bosstiary"); }}
            onClasses={() => { setHomeOpen(false); setTrackerMode("bestiary"); setViewMode("classes"); }}
            onBoostCreature={name => {
              const target = allBestiaryRows.find(row => row.name.toLocaleLowerCase("pt-BR") === name.toLocaleLowerCase("pt-BR"));
              if (target) { openCreatureDetails(target); return; }
              setQuery(name); setStatus("all"); setClassFilter("all"); setDifficultyFilter("all"); setEchoOnly(false); setAnimusFilter("all"); setPage(1); setViewMode("catalog"); setTrackerMode("bestiary"); setHomeOpen(false);
            }}
            onBoostBoss={name => { setBossQuery(name); setBossStatus("all"); setBossCategoryFilter("all"); setBossAppearanceFilter("all"); setBossPage(1); setBossPlanReset(value=>value+1); setTrackerMode("bosstiary"); setHomeOpen(false); }}
            onStatus={value => { setStatus(value); setQuery(""); setClassFilter("all"); setDifficultyFilter("all"); setEchoOnly(false); setAnimusFilter("all"); setPage(1); setViewMode("catalog"); setTrackerMode("bestiary"); setHomeOpen(false); }}
            onClass={name => { setClassFilter(name); setStatus("all"); setQuery(""); setDifficultyFilter("all"); setEchoOnly(false); setAnimusFilter("all"); setPage(1); setViewMode("catalog"); setTrackerMode("bestiary"); setHomeOpen(false); }}
          />
        ) : trackerMode === "bosstiary" ? (
          <>
            <BosstiaryStats dashboard={bossDashboard} />
            <section className="toolbar catalog-toolbar" aria-label="Filtros do Bosstiary">
              <div className="search-box">
                <Search size={17} />
                <input value={bossQuery} onChange={(event) => setBossQuery(event.target.value)} aria-label="Buscar boss" placeholder="Buscar boss" />
              </div>
              <select aria-label="Estado do Bosstiary" value={bossStatus} onChange={(event) => setBossStatus(event.target.value)}>
                <option value="all">Todos</option>
                <option value="progress">Em andamento</option>
                <option value="completed">Completos</option>
                <option value="not_started">Não iniciados</option>
              </select>
              <FilterDisclosure count={Number(bossCategoryFilter!=='all')+Number(bossAppearanceFilter!=='all')}>
              <label>Categoria<select aria-label="Categoria do boss" value={bossCategoryFilter} onChange={(event) => setBossCategoryFilter(event.target.value)}>
                <option value="all">Todas as categorias</option>
                {bossCategories.map((item) => (
                  <option key={item}>{item}</option>
                ))}
              </select></label>
              <label className="boss-appearance-filter"><span>Aparição / acesso</span><select aria-label="Filtrar aparição ou acesso do boss" value={bossAppearanceFilter} onChange={event=>setBossAppearanceFilter(event.target.value)}>
                <option value="all">Todas as aparições</option>
                {bossAppearanceOptions.map(([key,label])=><option key={key} value={key}>{label}</option>)}
              </select></label>
              {bossAppearanceFilter!=="all"&&<button type="button" className="secondary" onClick={()=>setBossAppearanceFilter("all")}>Limpar aparição</button>}
              <label>Ordenação<select aria-label="Ordenar bosses"
                value={`${bossSortState.key}:${bossSortState.direction}`}
                onChange={(event) => setBossSortState(parseSortValue(event.target.value))}
              >
                <option value="next_reward:asc">Próxima recompensa de BP</option><option value="remaining:asc">Mais próximos</option>
                <option value="progress:desc">Maior progresso</option>
                <option value="charm:desc">Mais Boss Points</option>
                <option value="efficiency:asc">Melhor eficiência</option>
                <option value="name:asc">Nome A-Z</option>
                <option value="name:desc">Nome Z-A</option>
                <option value="kills:desc">Mais kills registradas</option>
              </select></label>
              {(!online||isAdmin)&&<button type="button" onClick={syncBossCatalog} disabled={syncingBosses}>
                <Database size={16} />
                {syncingBosses ? "Sincronizando" : "Sincronizar bosses"}
              </button>}
                {(bossCategoryFilter!=='all'||bossAppearanceFilter!=='all')&&<button type="button" className="secondary" onClick={()=>{setBossCategoryFilter('all');setBossAppearanceFilter('all')}}>Limpar filtros adicionais</button>}
              </FilterDisclosure>
            </section>
            <BossTable key={`${selectedCharacterId??"no-character"}:${bossPlanReset}`} character={selectedCharacter}
              onDetails={setBossDetailTarget} favoriteIds={bossObjectiveIds} onFavorite={toggleBossObjective} favoriteDisabled={!selectedCharacterId || !favoritesReady || bossObjectiveBusy !== null}
              rows={bosstiaryRows}
              currentPage={bossPage}
              pageSize={bossPageSize}
              sortState={bossSortState}
              onPageChange={setBossPage}
              onPageSizeChange={setBossPageSize}
              onSortChange={setBossSortState}
              onManualUpdate={setBossManualTarget}
            />
          </>
        ) : (
          <>
            {firstGoalHint&&<section className="first-goal-hint" aria-label="Escolher primeiro objetivo"><Star size={22}/><div><strong>{favoriteIds.size?'Objetivo salvo':'Escolha uma criatura'}</strong><p>{favoriteIds.size?'Acompanhe os favoritos e próximos passos na sua jornada.':'Use a estrela ao lado da criatura que você quer completar.'}</p></div><button type="button" className="secondary" onClick={()=>{setFirstGoalHint(false);navigateMenu('journey')}}>Ver minha jornada<ChevronRight size={15}/></button><button type="button" className="icon-button" aria-label="Fechar orientação de objetivo" onClick={()=>setFirstGoalHint(false)}><X size={17}/></button></section>}
            <Stats dashboard={dashboard} dailyKills={selectedCharacterId ? dailyKills : 0} dailyKillsError={dailyKillsError} onDailyClick={() => setDailyKillsOpen(true)} />

            <nav className="subnav bestiary-subnav" aria-label="Bestiary views">
              <button type="button" className={viewMode === "catalog" ? "active" : ""} onClick={() => setViewMode("catalog")}>
                <Search size={16} />
                Catálogo
              </button>
              <button type="button" className={viewMode === "classes" ? "active" : ""} onClick={() => setViewMode("classes")}>
                <BarChart3 size={16} />
                Progresso por classe
              </button>
            </nav>

            {viewMode === "classes" ? (
              <ClassProgressView
                overall={overallProgress}
                rows={classProgressRows}
                onSelectClass={(name) => {
                  setClassFilter(name);
                  setViewMode("catalog");
                }}
              />
            ) : (
              <>
                <section className="toolbar catalog-toolbar bestiary-toolbar" aria-label="Filtros do catálogo">
                  <div className="search-box">
                    <Search size={17} />
                    <input value={query} onChange={(event) => setQuery(event.target.value)} aria-label="Buscar criatura" placeholder="Buscar criatura" />
                  </div>
                  <FilterDisclosure count={Number(status!=='all')+Number(classFilter!=='all')+Number(difficultyFilter!=='all')+Number(echoOnly)+Number(eventOnly)+Number(animusFilter!=='all')}>
                  <select aria-label="Estado do Bestiary" value={status} onChange={(event) => setStatus(event.target.value)}>
                    <option value="all">Todos</option>
                    <option value="progress">Em andamento</option>
                    <option value="completed">Completos</option>
                    <option value="not_started">Não iniciados</option>
                  </select>
                  <button type="button" className="priority-trigger" onClick={() => setPriorityOpen(true)}>
                    <Swords size={16} />
                    Próximos
                  </button>
                  <label>Classe<select aria-label="Classe da criatura" value={classFilter} onChange={(event) => setClassFilter(event.target.value)}>
                    <option value="all">Todas as classes</option>
                    {classes.map((item) => (
                      <option key={item}>{item}</option>
                    ))}
                  </select></label>
                  <label>Dificuldade<select aria-label="Dificuldade da criatura" value={difficultyFilter} onChange={(event) => setDifficultyFilter(event.target.value)}>
                    <option value="all">Todas as dificuldades</option>
                    {difficulties.map((item) => (
                      <option key={item}>{item}</option>
                    ))}
                  </select></label>
                  <label className="checkbox-filter">
                    <input type="checkbox" checked={echoOnly} onChange={(event) => setEchoOnly(event.target.checked)} />
                    <span>Echo Warden</span></label><label className="checkbox-filter" title="Criaturas de eventos sazonais catalogados, começando pelo Lightbearer"><input type="checkbox" checked={eventOnly} onChange={event=>setEventOnly(event.target.checked)}/><span>Criaturas de evento</span>
                  </label>
                  <select aria-label="Filtrar Animus Mastery" value={animusFilter} onChange={event => setAnimusFilter(event.target.value)}>
                    <option value="all">Animus: todos</option><option value="done">Animus conquistado</option><option value="pending">Animus pendente</option>
                  </select>

                  <label>Ordenação<select aria-label="Ordenar criaturas" value={`${sortState.key}:${sortState.direction}`} onChange={(event) => setSortState(parseSortValue(event.target.value))}>
                    <option value="remaining:asc">Mais próximos</option>
                    <option value="progress:desc">Maior progresso</option>
                    <option value="charm:desc">Mais Charm Points</option>
                    <option value="efficiency:asc">Melhor eficiência</option>
                    <option value="name:asc">Nome A-Z</option>
                    <option value="name:desc">Nome Z-A</option>
                    <option value="kills:desc">Mais kills registradas</option>
                  </select></label>
                    {(status!=='all'||classFilter!=='all'||difficultyFilter!=='all'||echoOnly||eventOnly||animusFilter!=='all')&&<button type="button" className="secondary" onClick={()=>{setStatus('all');setClassFilter('all');setDifficultyFilter('all');setEchoOnly(false);setEventOnly(false);setAnimusFilter('all')}}>Limpar filtros adicionais</button>}
                  <small className="bestiary-flags-help">Echo e Animus aparecem na lista somente quando conquistados. Use o lápis para marcar ou desmarcar.</small></FilterDisclosure>
                </section>

                <CreatureTable
                  rows={pageRows}
                  totalRows={catalogRows.length}
                  currentPage={currentPage}
                  totalPages={totalPages}
                  pageSize={pageSize}
                  sortState={sortState}
                  onPageChange={setPage}
                  onPageSizeChange={setPageSize}
                  onSortChange={setSortState}
                  onManualUpdate={setManualTarget}
                  onPlan={openCreatureDetails}
                  favoriteIds={favoriteIds} favoriteBusy={favoriteBusy} canFavorite={!!selectedCharacterId && favoritesReady} onFavorite={toggleObjective}
                />
              </>
            )}
          </>
        )}
        </PageTransition></RecoveryBoundary>
      </section>

      {objectivesOpen && selectedCharacterId && <HuntObjectivesDialog key={objectiveInitialTab} initialTab={objectiveInitialTab} characterId={selectedCharacterId} characterName={selectedCharacter?.name ?? ""}
        revision={dashboard} version={favoriteVersion} busy={favoriteBusy !== null || !favoritesReady} onFavorite={toggleObjective} onPlan={openCreatureDetails}
        onCatalog={() => { setObjectivesOpen(false); setHomeOpen(false); setTrackerMode("bestiary"); setViewMode("catalog"); setStatus("all"); setQuery(""); setClassFilter("all"); setDifficultyFilter("all"); setEchoOnly(false); setAnimusFilter("all"); }}
        onClose={() => setObjectivesOpen(false)} />}
      {manualTarget && selectedCharacterId && (
        <ManualDialog
          characterId={selectedCharacterId}
          item={manualTarget}
          onClose={() => setManualTarget(null)}
          onSaved={async () => {
            setManualTarget(null);
            await afterProgressChange();
            setToast({ tone: "ok", message: "Progresso atualizado" });
          }}
        />
      )}

      {bossDetailTarget && selectedCharacterId && <BossDetailDialog detail={bosstiary.find(row => row.boss_id === bossDetailTarget.boss_id) ?? bossDetailTarget} onClose={() => setBossDetailTarget(null)} onManualUpdate={setBossManualTarget} favorite={bossObjectiveIds.has(bossDetailTarget.boss_id)} favoriteDisabled={!favoritesReady || bossObjectiveBusy !== null} onFavorite={toggleBossObjective}/>}
      {bossManualTarget && selectedCharacterId && (
        <BossManualDialog
          characterId={selectedCharacterId}
          item={bossManualTarget}
          onClose={() => setBossManualTarget(null)}
          onSaved={async () => {
            setBossManualTarget(null);
            await afterProgressChange();
            setToast({ tone: "ok", message: "Boss atualizado" });
          }}
        />
      )}

      {plannerTarget && (
        <HuntPlannerDialog
          characterProfile={selectedCharacter}
          onEquipmentSaved={equipment=>{if(selectedCharacter)applyCharacterChange({...selectedCharacter,equipment})}}
          characterId={selectedCharacterId}
          item={plannerTarget}
          favorite={favoriteIds.has(plannerTarget.creature_id)} onFavorite={() => void toggleObjective(plannerTarget)}
          favoriteDisabled={!selectedCharacterId || !favoritesReady || favoriteBusy !== null}
          onClose={() => setPlannerTarget(null)}
        />
      )}

      {liveOpen&&selectedCharacter&&<Dialog title="Monitor ao vivo · Experimental" className="live-monitor-dialog" onClose={()=>setLiveOpen(false)}><React.Suspense fallback={<CreatureLoading label="Preparando monitor…"/>}><LiveHuntMonitor key={selectedCharacter.id} character={selectedCharacter} baseline={allBestiaryRows} request={api} online={!!online} onClose={()=>setLiveOpen(false)} onReview={text=>{if(selectedCharacterRef.current!==selectedCharacter.id)return;setHuntDraft(text);setLiveOpen(false);setHuntOpen(true)}}/></React.Suspense></Dialog>}
      {huntOpen && selectedCharacterId && (
        <HuntDialog
          characterId={selectedCharacterId}
          characters={characters}
          onViewHistory={recipient=>{selectCharacter(recipient.id);setHuntOpen(false);navigateMenu('hunt-history')}}
          initialText={huntDraft}
          onClose={() => {setHuntDraft("");setHuntOpen(false);if(quickHuntEntry.current){quickHuntEntry.current=false;requestAnimationFrame(()=>(window.matchMedia("(max-width:1050px)").matches?document.getElementById("mobile-quick-hunt-action"):(document.getElementById("quick-hunt-action")??document.querySelector<HTMLElement>(".summary-register-hunt")??document.querySelector<HTMLElement>(".workspace-title")))?.focus({preventScroll:true}));}}}
          onImported={async (recipient) => {
            setHistoryRevision(value => value + 1);
            await afterProgressChange();
            setToast({ tone: "ok", message: `Hunt importada para ${recipient.name}` });
          }}
        />
      )}
      {dailyKillsOpen && selectedCharacterId && <DailyKillsDialog characterId={selectedCharacterId} onClose={() => setDailyKillsOpen(false)} />}
      {changesOpen && selectedCharacterId && <ProgressHistoryDialog characterId={selectedCharacterId} characterName={selectedCharacter?.name ?? ""} onClose={() => setChangesOpen(false)} onChanged={afterProgressChange} />}
      {bazaarOpen && selectedCharacterId && <BazaarDialog characterId={selectedCharacterId} onClose={() => setBazaarOpen(false)} />}


      {lootTrackerOpen && selectedCharacterId && (
        <LootTrackerDialog characterId={selectedCharacterId} onClose={() => setLootTrackerOpen(false)} />
      )}

      {pawFurOpen && selectedCharacterId && (
        <PawFurDialog characterId={selectedCharacterId} creatures={creatures} onClose={() => setPawFurOpen(false)} />
      )}

      {priorityOpen && <PriorityModal dashboard={dashboard} onClose={() => setPriorityOpen(false)} onSelect={id => {
        const item = allBestiaryRows.find(row => row.creature_id === id);
        if (item) { setPriorityOpen(false); openCreatureDetails(item); }
      }} />}

      {imbuementsOpen && <Dialog title="Comparador de imbuements" onClose={() => setImbuementsOpen(false)} className="imbuement-dialog"><React.Suspense fallback={<CreatureLoading label="Carregando calculadora…" />}><ImbuementCalculator key={selectedCharacter?.world || "sem-mundo"} world={selectedCharacter?.world || ""} request={api} characterId={selectedCharacter?.id}/></React.Suspense></Dialog>}
      {partyShareOpen && <Dialog title="Exp share" onClose={()=>setPartyShareOpen(false)}><PartyShare level={selectedCharacter?.level}/></Dialog>}
      {staminaOpen && <StaminaDialog characterId={selectedCharacterId} characterName={selectedCharacter?.name??'Personagem'} onClose={() => setStaminaOpen(false)} />}

      {exportData && (
        <ExportDialog text={exportData.text} fileName={exportData.fileName} onClose={() => setExportData(null)} />
      )}

      {selectedCharacter && activeNavigation!=="dashboard" && <QuickHuntButton characterName={selectedCharacter.name} disabled={loading} onClick={() => {quickHuntEntry.current=true;setMobileMenuOpen(false);setHuntOpen(true);requestAnimationFrame(()=>document.querySelector<HTMLTextAreaElement>('[role="dialog"] textarea')?.focus());}}/>}
      <MobileNavigation active={activeNavigation} online={!!online} characterName={selectedCharacter?.name} disabled={loading} drawerOpen={mobileMenuOpen} onNavigate={navigateMenu} onHunt={()=>{quickHuntEntry.current=true;setHuntOpen(true)}}/>

      <CompletionCelebration/>
      {toast && (
        <button type="button" className={`toast ${toast.tone}`} onClick={() => setToast(null)}>
          {toast.tone === "error" ? <AlertCircle size={18} /> : <Check size={18} />}
          {toast.message}
        </button>
      )}
    {exportLoading && <Dialog title="Preparando ficha técnica" onClose={()=>{exportRequest.current++;setExportLoading(false)}}><CreatureLoading label="Reunindo perfil, progresso e acessos…"/></Dialog>}
    {planningTool && <Dialog title={planningTool==='letters'?'Letters de hunt':planningTool==='bounties'?'Bounties e Talismã':planningTool==='charms'?'Charm Planner':'Calculadora de Blessings'} onClose={()=>setPlanningTool(null)} className={planningTool==='letters'?"letters-dialog":"planning-dialog"}>{planningTool==='letters'?<LetterTools characterName={selectedCharacter?.name} vocation={selectedCharacter?.vocation}/>:planningTool==='blessings'?<Blessings key={selectedCharacterId} level={selectedCharacter?.level}/>:selectedCharacter?planningTool==='bounties'?<Bounties initialTab={bountyInitialTab} key={selectedCharacter.id} character={selectedCharacter} request={api} onCreature={id=>{const row=allBestiaryRows.find(r=>r.creature_id===id);if(row){setPlanningTool(null);openCreatureDetails(row)}}}/>:<CharmPlanner onTalisman={()=>{setBountyInitialTab("talisman");setPlanningTool("bounties")}} key={selectedCharacter.id} character={selectedCharacter} request={api}/>:<p>Selecione um personagem.</p>}</Dialog>}
    </main></QuestAccessProvider></PageStateProvider>
  );
}


function AnimatedNumber({ value }: { value: number }) {
  const [display, setDisplay] = useState(value);
  const current = useRef(value);
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) { current.current = value; setDisplay(value); return; }
    let frame = 0;
    const from = current.current;
    const started = performance.now();
    const tick = (now: number) => {
      const progress = Math.min(1, (now - started) / 450);
      current.current = Math.round(from + (value - from) * (1 - (1 - progress) ** 3));
      setDisplay(current.current);
      if (progress < 1) frame = requestAnimationFrame(tick);
    };
    if (from !== value) frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [value]);
  return <><span aria-hidden="true">{formatNumber(display)}</span><span className="visually-hidden">{formatNumber(value)}</span></>;
}

function CharacterManager({ characters, activeId, onSelect, onChange, onClose }: {
  characters: Character[];
  activeId: number | null;
  onSelect: (id: number) => void;
  onChange: (character: Character | null, deletedId?: number) => void;
  onClose: () => void;
}) {
  const online = useOnline();
  const [editing, setEditing] = useState<Character | null>(null);
  const [creating, setCreating] = useState(characters.length===0);
  const [deleting, setDeleting] = useState<Character | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function makeMain(character: Character) {
    if (busy) return;
    setBusy(true); setError("");
    try { onChange(await api<Character>(`/characters/${character.id}/main`, { method: "POST" })); }
    catch (err) { setError(err instanceof Error ? err.message : "Falha ao definir principal"); }
    finally { setBusy(false); }
  }

  async function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = new FormData(event.currentTarget);
    const name = String(form.get("name") ?? "").trim();
    if (!name) { setError("Informe o nome do personagem."); return; }
    setBusy(true);
    setError("");
    try {
      const updated = await api<Character>(editing ? `/characters/${editing.id}` : "/characters", {
        method: editing ? "PATCH" : "POST",
        body: JSON.stringify({
          name, world: String(form.get("world") ?? "").trim() || null,
          level: Number(form.get("level")), vocation: form.get("vocation") || null,
          gender: form.get('gender') || null,
          skills: Object.fromEntries(skillDefinitions.map(({key})=>{const value=String(form.get(`skill_${key}`)??'').trim();return [key,value===''?null:Number(value)]})),
          ...(!editing && online ? {guild_public: form.get("guild_public") === "on"} : {}),
        }),
      });
      onChange(updated);
      setEditing(null);
      setCreating(false);
      if(!editing&&characters.length===0)onSelect(updated.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao salvar personagem");
    } finally { setBusy(false); }
  }

  async function remove() {
    if (!deleting || busy) return;
    setBusy(true);
    setError("");
    try {
      await api(`/characters/${deleting.id}`, { method: "DELETE" });
      onChange(null, deleting.id);
      setDeleting(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao excluir personagem");
    } finally { setBusy(false); }
  }

  const vocations = ["Knight", "Elite Knight", "Paladin", "Royal Paladin", "Sorcerer", "Master Sorcerer", "Druid", "Elder Druid", "Monk", "Exalted Monk"];
  return <Dialog title="Seus personagens" onClose={() => { if (!busy) onClose(); }}>
    <div className="dialog-stack wide">
      {error && <p role="alert" className="form-error">{error}</p>}
      {deleting ? <>
        <p>Excluir <strong>{deleting.name} (#{deleting.id})</strong>? O progresso e as hunts deste cadastro serão removidos permanentemente.</p>
        <div className="dialog-actions">
          <button type="button" disabled={busy} onClick={() => { setDeleting(null); setError(""); }}>Cancelar</button>
          <button type="button" className="danger-button" disabled={busy} onClick={() => void remove()}>Excluir personagem</button>
        </div>
      </> : creating || editing ? <form className="dialog-stack" onSubmit={save}>
        <h4>{editing ? `Editar personagem #${editing.id}` : "Novo personagem"}</h4>
        <label>Nome<input name="name" required defaultValue={editing?.name ?? ""} /></label>
        <label>Mundo<WorldSelect request={api} name="world" defaultValue={editing?.world ?? ""} emptyLabel="Mundo não informado"/></label>
        <label>Nível<input name="level" type="number" min="0" step="1" defaultValue={editing?.level || ""} /></label>
        <label>Vocação<select name="vocation" defaultValue={editing?.vocation ?? ""}>
          <option value="">Não informada</option>
          {editing?.vocation && !vocations.includes(editing.vocation) && <option>{editing.vocation}</option>}
          {vocations.map(vocation => <option key={vocation}>{vocation}</option>)}
        </select></label>
        <label>Gênero do personagem<select name="gender" defaultValue={editing?.gender??''}><option value="">Não informado</option><option value="male">Masculino</option><option value="female">Feminino</option></select><small className="home-support">Define o avatar do card. Não altera a vocação nem o progresso.</small></label>
        <details className="character-skills-form" open={!!editing&&Object.keys(editing.skills??{}).length>0}><summary>Skills do personagem <span>opcional</span></summary><p className="home-support">Informe os valores base, sem bônus temporários ou de equipamentos. Deixe vazio o que não souber.</p><div>{skillDefinitions.map(({key,label})=><label key={key}>{label}<input name={`skill_${key}`} type="number" min="0" max="1000" step="1" defaultValue={editing?.skills?.[key]??''} placeholder="Não informado"/></label>)}</div><small className="home-support">As skills registradas são uma referência do personagem. Ainda não alteram a ordem das hunts nem estimam XP ou segurança.</small></details>
        {!editing && online && <label className="visibility-choice"><span><input type="checkbox" name="guild_public" defaultChecked disabled={busy}/> Personagem público na comunidade</span><small>Outros usuários poderão ver seu progresso e compará-lo. Desmarque para criar um personagem privado. Você pode alterar isso em Configurações.</small></label>}
        <div className="dialog-actions">
          <button type="button" disabled={busy} onClick={() => { setEditing(null); setCreating(false); setError(""); }}>Cancelar</button>
          <button type="submit" disabled={busy}>{busy ? "Salvando…" : "Salvar"}</button>
        </div>
      </form> : <>
        <p className="character-selection-note">O principal é selecionado ao abrir ou recarregar o tracker. Durante a sessão, só você muda o personagem ativo.</p>
        <div className="dialog-actions">
          <button type="button" onClick={() => { setCreating(true); setError(""); }}><UserPlus size={16} /> Novo personagem</button>
        </div>
        {characters.length === 0 ? <p>Nenhum personagem cadastrado.</p> : <div className="preview-list">
          {[...characters].sort((a, b) => Number(!!b.is_main) - Number(!!a.is_main)).map(character => <div className={`preview-row character-manager-row ${character.id === activeId ? "is-active" : ""}`} key={character.id}>
            <div><strong className="character-heading"><VocationIcon vocation={character.vocation} />{character.name}</strong><div className="character-badges">{character.is_main && <span><Star size={12} fill="currentColor" /> Principal</span>}{character.id === activeId && <span>Em uso</span>}</div><span>{character.world || "Sem mundo"} · Nível {character.level || "-"}</span><div className="character-vocation-label">{character.vocation || "Vocação não informada"} · {genderLabel(character.gender)}</div><CharacterSkillSummary vocation={character.vocation} skills={character.skills}/></div>
            <div className="dialog-actions">
              <button type="button" className="small-button" disabled={busy || character.id === activeId} onClick={() => onSelect(character.id)}>Usar personagem</button>
              {!character.is_main && <button type="button" className="small-button character-main-button" disabled={busy} onClick={() => void makeMain(character)}><Star size={13} /> Tornar principal</button>}
              <button type="button" className="small-button" disabled={busy} onClick={() => { setEditing(character); setError(""); }}>Editar</button>
              <button type="button" className="danger-button" disabled={busy} onClick={() => { setDeleting(character); setError(""); }}>Excluir</button>
            </div>
          </div>)}
        </div>}
      </>}
    </div>
  </Dialog>;
}

type DailyBoost = { status: "available" | "unavailable"; name: string | null; image_url: string | null; animated_image_url?: string | null; updated_at: string | null; checked_at?: string | null };
function BoostSprite({ item, animate, kind }: { item: DailyBoost; animate: boolean; kind: string }) {
  const [failed, setFailed] = useState<string[]>([]);
  const source = [animate ? item.animated_image_url : null, item.image_url].find(url => url && !failed.includes(url));
  return source ? <img src={source} alt="" onError={() => setFailed(current => [...current, source])} /> : kind === "creature" ? <ShieldCheck size={26} /> : <Trophy size={26} />;
}
function DailyBoosts({ onCreature, onBoss, compact=false }: { compact?:boolean; onCreature: (name: string) => void; onBoss: (name: string) => void }) {
  const [animate, setAnimate] = useState(() => !window.matchMedia("(prefers-reduced-motion: reduce)").matches && localStorage.getItem("tracker:animated-boosts") !== "false");
  const [data, setData] = useState<{ creature: DailyBoost; boss: DailyBoost } | null>(null);
  const [error, setError] = useState(false);
  const [busy, setBusy] = useState(false);
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    let stopped = false;
    let pending = false;
    async function load(force = false) {
      if (pending) return;
      pending = true;
      setBusy(true);
      try {
        const result = await api<NonNullable<typeof data>>(force ? "/daily-boosts?refresh=true" : "/daily-boosts");
        if (!stopped) { setData(result); setError(false); }
      } catch { if (!stopped) { setData(null); setError(true); } }
      finally { pending = false; if (!stopped) setBusy(false); }
    }
    void load(revision > 0);
    const timer = window.setInterval(() => { if (!document.hidden) void load(); }, 60000);
    const focus = () => { void load(); };
    const visibility = () => { if (!document.hidden) void load(); };
    window.addEventListener("focus", focus);
    document.addEventListener("visibilitychange", visibility);
    return () => { stopped = true; window.clearInterval(timer); window.removeEventListener("focus", focus); document.removeEventListener("visibilitychange", visibility); };
  }, [revision]);
  return <section className={`home-card daily-boosts ${compact ? "daily-boosts-compact" : ""}`}>
    <div className="home-card-heading"><div><p className="eyebrow">Fique de olho</p><h3>Boostados do dia</h3></div><div className="boost-controls"><button type="button" className="home-text-button" aria-pressed={animate} onClick={() => setAnimate(value => { localStorage.setItem("tracker:animated-boosts", String(!value)); return !value; })}>{animate ? "Pausar sprites" : "Animar sprites"}</button><button type="button" className="icon-button" title="Atualizar boostados" aria-label="Atualizar boostados" disabled={busy} onClick={() => setRevision(value => value + 1)}><RefreshCw size={16} className={busy ? "spin" : ""} /></button></div></div>
    <div className="boost-grid">{(["creature", "boss"] as const).map(kind => {
      const item = data?.[kind];
      const available = item?.status === "available" && !!item.name;
      const timestamp = item?.updated_at || item?.checked_at;
      const sourceTime = timestamp && !Number.isNaN(new Date(timestamp).valueOf()) ? new Date(timestamp).toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }) : null;
      return <button key={kind} className="boost-card" disabled={!available} onClick={() => { if (item?.name) (kind === "creature" ? onCreature : onBoss)(item.name); }}>
        <span className="boost-avatar">{available ? <BoostSprite key={item.name} item={item} animate={animate} kind={kind} /> : kind === "creature" ? <ShieldCheck size={26} /> : <Trophy size={26} />}</span>
        <span className="boost-info"><small>{kind === "creature" ? "Criatura boostada" : "Boss boostado"}</small><strong>{available ? item.name : busy ? <CreatureLoading compact label="Consultando…" /> : "Indisponível no momento"}</strong><small>{available ? kind === "creature" ? "Ver detalhes e locais de hunt" : "Ver no catálogo" : "O restante do tracker continua disponível."}</small>{available && sourceTime && <small>{item.updated_at ? "Dados da fonte" : "Consultado"}: {sourceTime}</small>}</span>
        {available && <Search size={16} />}
      </button>;
    })}</div>
    <p className="home-support boost-source">Dados: <a href="https://tibiadata.com" target="_blank" rel="noreferrer">TibiaData</a> · sprites: <a href="https://tibiadata.bytewizards.de" target="_blank" rel="noreferrer">ByteWizards</a> · consulta a cada minuto. A fonte também utiliza cache.{error && " Não foi possível consultar a fonte."}</p>
  </section>;
}

function DashboardCharts({ overall, classes, onStatus, onClass }: { overall: Omit<ClassProgress, "name">; classes: ClassProgress[]; onStatus: (status: string) => void; onClass: (name: string) => void }) {
  const complete = completionPercent(overall.completed, overall.total);
  const ongoing = completionPercent(overall.inProgress, overall.total);
  const states = [
    { label: "Completas", count: overall.completed, color: "var(--chart-complete, #28795b)", filter: "completed" },
    { label: "Em andamento", count: overall.inProgress, color: "var(--chart-progress, #ac752a)", filter: "progress" },
    { label: "Não iniciadas", count: overall.notStarted, color: "var(--chart-pending, #75887b)", filter: "not_started" },
  ];
  const topClasses = [...classes].filter(row => row.killsEarned > 0)
    .sort((a, b) => killProgressPercent(b.killsEarned, b.killsTotal) - killProgressPercent(a.killsEarned, a.killsTotal)).slice(0, 5);
  return <section className="dashboard-charts" aria-label="Gráficos de progresso">
    <article className="home-card">
      <div className="home-card-heading"><div><p className="eyebrow">O mapa da sua jornada</p><h3>Estado do Bestiary</h3></div><ShieldCheck size={20} /></div>
      <div className="dashboard-donut-layout"><div className="dashboard-donut">
        <svg viewBox="0 0 128 128" role="img" aria-label={`${overall.completed} completas, ${overall.inProgress} em andamento e ${overall.notStarted} não iniciadas`}>
          <circle cx="64" cy="64" r="52" fill="none" stroke="var(--chart-pending, #75887b)" strokeWidth="13" />
          <g transform="rotate(-90 64 64)">
            <circle cx="64" cy="64" r="52" fill="none" stroke="var(--chart-complete, #28795b)" strokeWidth="13" pathLength="100" strokeDasharray={`${complete} ${100 - complete}`} />
            <circle cx="64" cy="64" r="52" fill="none" stroke="var(--chart-progress, #ac752a)" strokeWidth="13" pathLength="100" strokeDasharray={`${ongoing} ${100 - ongoing}`} strokeDashoffset={-complete} />
          </g>
        </svg><div className="dashboard-donut-label"><strong>{complete.toLocaleString("pt-BR", { maximumFractionDigits: 1 })}%</strong><span>completo</span></div>
      </div><div className="dashboard-chart-legend">{states.map(state => <button key={state.filter} onClick={() => onStatus(state.filter)}><i style={{ background: state.color }} /><span>{state.label}</span><strong>{formatNumber(state.count)}</strong></button>)}</div></div>
      <p className="home-support">Selecione um estado para ver as criaturas no catálogo.</p>
    </article>
    <article className="home-card">
      <div className="home-card-heading"><div><p className="eyebrow">Cada classe, um objetivo</p><h3>Classes em evolução</h3></div><BarChart3 size={20} /></div>
      {topClasses.length ? <div className="dashboard-class-chart">{topClasses.map(row => {
        const percent = killProgressPercent(row.killsEarned, row.killsTotal);
        return <button key={row.name} onClick={() => onClass(row.name)} title={`${formatNumber(row.killsEarned)} de ${formatNumber(row.killsTotal)} kills válidas`}><span>{row.name}</span><progress max={100} value={percent} aria-label={`Progresso da classe ${row.name}`} /><strong>{percent.toLocaleString("pt-BR", { maximumFractionDigits: 1 })}%</strong></button>;
      })}</div> : <p className="home-support">Registre suas kills para acompanhar a evolução por classe.</p>}
      <p className="home-support">Até 5 classes com maior progresso por kills válidas.</p>
    </article>
  </section>;
}

function BossObjectivesPanel({ rows, favoriteIds, onDetails, onCatalog }: { rows: BosstiaryItem[]; favoriteIds: ReadonlySet<number>; onDetails: (item: BosstiaryItem) => void; onCatalog: () => void }) {
  const [tab, setTab] = useState("objectives");
  const [expanded, setExpanded] = useState(false);
  const saved = rows.filter(item => favoriteIds.has(item.boss_id));
  const nearest = closestBossStages(rows);
  const active = tab === "objectives" ? saved.sort((a,b) => (nextBossStage(a)?.remaining ?? Infinity) - (nextBossStage(b)?.remaining ?? Infinity) || a.name.localeCompare(b.name)) : nearest;
  const shown = expanded ? active : active.slice(0, 6);
  return <section className="home-card boss-objectives-panel"><div className="home-card-heading"><div><p className="eyebrow">SEU PRÓXIMO BOSS POINT</p><h3><Trophy size={20}/> Objetivos de bosses</h3></div><button className="home-text-button" onClick={onCatalog}>Explorar Bosstiary <ChevronRight size={15}/></button></div>
    <div className="bestiary-layout-toggle boss-objective-tabs" role="group" aria-label="Objetivos de bosses"><button type="button" aria-pressed={tab === "objectives"} onClick={() => {setTab("objectives");setExpanded(false)}}><Star size={15}/> Fixados ({saved.length})</button><button type="button" aria-pressed={tab === "next"} onClick={() => {setTab("next");setExpanded(false)}}><Target size={15}/> Próximos estágios ({nearest.length})</button></div>
    <p className="home-support">{tab === "objectives" ? "Seus bosses favoritos, salvos para este personagem." : "Bosses em andamento, ordenados pelas kills que faltam até a próxima recompensa."}</p>
    {shown.length ? <div className="home-targets">{shown.map(item => {const next = nextBossStage(item);return <button type="button" className="home-target" key={item.boss_id} onClick={() => onDetails(item)}><div className="home-target-top"><BossAvatar item={item} size="sm"/><div><strong>{item.name}</strong><span>{item.category}{favoriteIds.has(item.boss_id) && " · ★ Objetivo"}</span></div></div>{next ? <><span className="boss-next-reward">{next.remaining === 1 ? "Falta 1 kill" : `Faltam ${formatNumber(next.remaining)} kills`} · +{next.points} BP</span><ProgressBar value={next.percent}/><small>Estágio {next.stage}/3 · {formatNumber(item.kills)} / {formatNumber(next.goal)} kills</small></> : <><span className="boss-next-reward"><Check size={15}/> Bosstiary completo</span><small>{item.boss_points_earned} Boss Points conquistados</small></>}<small>Ver informações do boss</small></button>})}</div> : <div className="home-no-targets"><Star size={25}/><p>{tab === "objectives" ? "Fixe bosses pela estrela no Bosstiary para montar sua lista pessoal." : "Registre kills de bosses para acompanhar suas próximas recompensas."}</p><button className="home-text-button" onClick={onCatalog}>Abrir Bosstiary</button></div>}
    {active.length > 6 && <button type="button" className="home-text-button" onClick={() => setExpanded(!expanded)}>{expanded ? "Mostrar menos" : `Ver todos (${active.length})`}</button>}
  </section>;
}

function HomeDashboard({ firstStepsPreview,onCloseFirstSteps,onWorldBoardHelp, section, onSection, character, loading, overall, dashboard, bossDashboard, rows, classes, dailyKills, dailyError, onManage, onHunt, onHistory, onDaily, onStamina, onPlan, onCatalog, onBosses, onClasses, onBoostCreature, onBoostBoss, onImport, onCompare, onStatus, onClass, onChanges, onObjectives, favoriteVersion, onImbuements, bossRows, bossObjectiveIds, onBossDetails }: {
  firstStepsPreview:boolean;onCloseFirstSteps:()=>void;onWorldBoardHelp:()=>void;
  section: "summary" | "progress" | "objectives" | "bosses" | "today" | "worldboard";
  onSection: (section: "summary" | "progress" | "objectives" | "bosses" | "today" | "worldboard") => void;
  character: Character | null; loading: boolean; overall: Omit<ClassProgress, "name">;
  dashboard: Dashboard | null; bossDashboard: BosstiaryDashboard | null; rows: BestiaryItem[];
  classes: ClassProgress[];
  dailyKills: number | null; dailyError: boolean; onManage: () => void; onHunt: () => void;
  onHistory: () => void; onDaily: () => void; onStamina: () => void; onPlan: (row: BestiaryItem) => void;
  onCatalog: () => void; onBosses: () => void; onClasses: () => void;
  onBoostCreature: (name: string) => void; onBoostBoss: (name: string) => void;
  onImport?: () => void;
  onCompare?: () => void;
  onStatus: (status: string) => void; onClass: (name: string) => void;
  onChanges: () => void;
  onImbuements: () => void;
  onObjectives: () => void; favoriteVersion: number;
  bossRows: BosstiaryItem[]; bossObjectiveIds: ReadonlySet<number>; onBossDetails: (item: BosstiaryItem) => void;
}) {
  const onlineBoard=useOnline();
  const questAccess=useQuestAccess();
  const[guideProvidesHunt,setGuideProvidesHunt]=useState(false);
  const [share,setShare]=useState<{id:number;data:CharacterSummary}|null>(null);
  const [goals, setGoals] = useState<CharacterGoals | null>(null);
  useEffect(() => {
    let stopped = false;
    setGoals(null);
    const load = () => {
      if (!character) { setGoals(null); return; }
      void api<CharacterGoals>(`/characters/${character.id}/goals`).then(value => { if (!stopped) setGoals(value); }).catch(() => { if (!stopped) setGoals(null); });
    };
    load(); window.addEventListener("tracker:goals-changed", load);
    return () => { stopped = true; window.removeEventListener("tracker:goals-changed", load); };
  }, [character?.id]);
  const percent = killProgressPercent(overall.killsEarned, overall.killsTotal);
  const next = rows.filter(row => row.kills > 0 && !row.completed)
    .sort((a, b) => a.remaining_kills - b.remaining_kills || a.name.localeCompare(b.name)).slice(0, 3);
  const goal = goals?.daily_valid_kills ?? 0;
  const goalPercent = goal > 0 ? Math.min(100, ((dailyKills ?? 0) / goal) * 100) : 0;
  if(section==="worldboard") return <WorldBoard onOpenCreature={id=>{const row=rows.find(row=>row.creature_id===id);if(row)onPlan(row)}} key={character?.id??"none"} character={character} online={!!onlineBoard} request={api} onHelp={onWorldBoardHelp} renderDialog={(content,close)=><Dialog title="World Board · conferir registro" onClose={close}>{content}</Dialog>}/>;
  if(section==="today") return <div className="home-dashboard"><div className="section-page-heading"><h3>Hoje em Tibia</h3><button className="secondary" onClick={()=>onSection("summary")}>Dashboard</button></div><DailyBoosts onCreature={onBoostCreature} onBoss={onBoostBoss}/><RashidDaily load={loadDailyRashid}/></div>;
  if(loading&&!character)return <CreatureLoading label="Preparando seu espaço…"/>;
  if (!character) return <div className="home-dashboard"><section className="home-empty home-card">
    <span className="home-symbol"><ShieldCheck size={32} /></span>
    <p className="eyebrow">Sua próxima conquista começa aqui</p><h3>Todos os seus personagens em um só lugar.</h3>
    <p>Acompanhe o Bestiary, registre suas hunts e encontre seu próximo objetivo.</p>
    <div className="home-welcome-actions"><button onClick={onManage}><UserPlus size={17} /> Criar personagem</button>
    {onImport && <button className="welcome-import" onClick={onImport}><Upload size={17} /> Importar progresso offline</button>}</div>
    {onImport && <span className="home-empty-note">Já usava o tracker offline? Traga seus personagens e progresso com o arquivo JSON exportado.</span>}
  </section></div>;
  if (loading) return <section className="home-card"><CreatureLoading label="Preparando seu resumo…" /></section>;
  if(section==="summary") {
    const data=characterSummary({name:character.name,world:character.world,level:character.level,vocation:character.vocation,gender:character.gender,cosmetics:character.cosmetics,skills:character.skills,validKills:overall.killsEarned,requiredKills:overall.killsTotal,completed:overall.completed,totalCreatures:overall.total,inProgress:overall.inProgress,charmPoints:dashboard?.summary.charm_points_earned,echoWardens:dashboard?.summary.echo_warden_completed,animusMasteries:dashboard?.summary.animus_masteries,animusBonus:dashboard?.summary.animus_xp_bonus,bossPoints:bossDashboard?.summary.boss_points_earned,bossPointsTotal:bossDashboard?.summary.boss_points_total,bossesCompleted:bossDashboard?.summary.completed,bossesTotal:bossDashboard?.summary.total,questsCompleted:questAccess.data?.summary.completed,accessUnlocked:questAccess.data?.summary.unlocked,accessTotal:questAccess.data?.summary.milestones});
    return <>{onlineBoard&&<GettingStarted key={character.id} request={api} onHunt={onHunt} onCatalog={onCatalog} onHuntEntryChange={setGuideProvidesHunt} onManage={onManage} preview={firstStepsPreview} onPreviewClose={onCloseFirstSteps}/>}<DashboardSummary characterId={character.id} nextAction={<DashboardNextAction key={character.id} characterId={character.id} revision={dashboard} accessRevision={questAccess.data} request={api} avatar={item=><CreatureAvatar item={item} size="sm"/>} onPlan={onPlan} onExplore={()=>onSection("objectives")} onManage={onManage}/>} charmBase={dashboard?.summary.base_charm_points_earned??null} charmEcho={dashboard?.summary.echo_warden_charm_points_earned??null} weekly={<WeeklyKillsSummary key={character.id} characterId={character.id} revision={dashboard} request={api} dailyKills={dailyKills} dailyError={dailyError} goal={goals?.daily_valid_kills??null} onDaily={onDaily} onProgress={()=>onSection("progress")}/>} hero={<DashboardHero character={data} load={loadDailyRashid} onLocation={()=>onSection("today")} onProfile={()=>onlineBoard?window.dispatchEvent(new CustomEvent('tracker:open-community',{detail:{profileId:character.id}})):onManage()}/>} showHuntAction={!guideProvidesHunt} data={data} onHunt={onHunt} onHistory={onHistory} onCompare={onCompare} onJourney={()=>window.dispatchEvent(new Event('tracker:open-journey'))} onShare={()=>setShare({id:character.id,data})} onCatalog={onCatalog} onBosses={onBosses} onToday={()=>onSection("today")} today={<><DailyBoosts compact onCreature={onBoostCreature} onBoss={onBoostBoss}/></>}/>{character&&<CharacterStamina compact characterId={character.id} name={character.name} request={api}/>} {onlineBoard&&<WorldBoardNotice characterId={character.id} world={character.world} request={api} onOpen={()=>onSection("worldboard")}/>}{share?.id===character.id&&<Dialog title="Compartilhar personagem" className="character-share-dialog" onClose={()=>setShare(null)}><React.Suspense fallback={<CreatureLoading label="Preparando card…"/>}><CharacterShareCard data={share.data} onClose={()=>setShare(null)}/></React.Suspense></Dialog>}</>;
  }
  return <div className="home-dashboard">
    {<div className="section-page-heading"><div><h3>{section === "progress" ? "Evolução e metas" : section === "bosses" ? "Objetivos de bosses" : "Objetivos e planejador"}</h3><p className="home-support">{section === "progress" ? "Gráficos, metas diárias e sequência de dias do personagem." : section === "bosses" ? "Bosses fixados e próximas recompensas por estágio." : "Favoritos e locais para planejar seu próximo bestiário."}</p></div><button className="secondary" onClick={() => onSection("summary")}><LayoutDashboard size={15}/> Dashboard</button></div>}
    {section === "progress" && <><DashboardCharts overall={overall} classes={classes} onStatus={onStatus} onClass={onClass} />
    <EvolutionPanel characterId={character.id} revision={dashboard} onGoals={onDaily} />
    <StreakCard key={character.id} characterId={character.id} revision={dashboard} onGoals={onDaily} request={api} />
    </>}
    {section === "bosses" && <BossObjectivesPanel rows={bossRows} favoriteIds={bossObjectiveIds} onDetails={onBossDetails} onCatalog={onBosses}/>}
    {section === "objectives" && <HuntObjectivesPreview characterId={character.id} revision={dashboard} version={favoriteVersion} onOpen={onObjectives} onCatalog={onCatalog} onPlan={onPlan} />}
    {(section === "progress") && <div className="home-progress-grid">
      <section className="home-card">
        <div className="home-card-heading"><div><p className="eyebrow">Sua evolução</p><h3>Bestiary por kills válidas</h3></div><BarChart3 size={21} /></div>
        <div className="home-progress-value"><strong>{percent.toLocaleString("pt-BR", { maximumFractionDigits: 2 })}%</strong><span>do catálogo concluído por kills</span></div>
        <progress className="home-progress" max={100} value={percent} aria-label="Progresso por kills válidas" />
        <p className="home-support">{formatNumber(overall.killsEarned)} / {formatNumber(overall.killsTotal)} kills · excedentes não entram no cálculo</p>
        <div className="home-progress-legend"><span><i /> {formatNumber(overall.completed)} completas</span><span><i /> {formatNumber(overall.inProgress)} em andamento</span></div>
        <button className="home-text-button" onClick={onClasses}>Explorar progresso por classe <ArrowUpDown size={14} /></button>
      </section>
      <button className="home-card home-daily" onClick={onDaily}>
        <div className="home-card-heading"><div><p className="eyebrow">Seu ritmo de hoje</p><h3>Kills válidas</h3></div><Swords size={21} /></div>
        <strong className={dailyError || dailyKills === null ? "home-daily-status" : "home-daily-number"}>{dailyError ? "Não foi possível carregar" : dailyKills === null ? <CreatureLoading compact label="Carregando kills…" /> : formatNumber(dailyKills)}</strong>
        {goal > 0 ? <><progress className="home-progress" max={100} value={goalPercent} aria-label="Progresso da meta diária" /><p className="home-support">{goalPercent >= 100 ? "Meta atingida!" : `Faltam ${formatNumber(Math.max(0, goal - (dailyKills ?? 0)))} para sua meta`} · meta de {formatNumber(goal)}</p></> : <p className="home-support">Defina uma meta diária e acompanhe seu ritmo.</p>}
        <span className="home-text-button">Ver detalhes e ajustar meta <ArrowUpDown size={14} /></span>
      </button>
    </div>}
    {(section === "objectives") && <section className="home-card">
      <div className="home-card-heading"><div><p className="eyebrow">Falta pouco</p><h3>Próximas conquistas</h3></div><button className="home-text-button" onClick={onCatalog}>Ver catálogo <Search size={15} /></button></div>
      {next.length ? <div className="home-targets">{next.map(row => <button className="home-target" key={row.creature_id} onClick={() => onPlan(row)}>
        <div className="home-target-top"><CreatureAvatar item={row} size="sm" /><div><strong>{row.name}</strong><span>{formatNumber(row.remaining_kills)} kills restantes · +{row.charm_points} CP</span></div></div>
        <ProgressBar value={row.progress_percent} stages={stagesFor(row)} /><small>Explorar locais de hunt</small>
      </button>)}</div> : <div className="home-no-targets"><Swords size={24} /><p>Suas próximas conquistas aparecerão aqui quando houver criaturas em andamento.</p><button className="home-text-button" onClick={onHunt}>Registrar primeira hunt</button></div>}
    </section>}

  </div>;
}

function CommunityEntry({ onCompare, characterId }: { onCompare: () => void; characterId?: number }) {
  return <section className="home-community"><div className="home-community-symbol"><Users size={28} /></div><div><p className="eyebrow">EVOLUA EM COMUNIDADE</p><h3>Quem está à frente no Bestiary?</h3><p>Compare suas conquistas, encontre diferenças e escolha seu próximo objetivo.</p><div className="home-community-tags"><span><Sparkles size={14} /> Charm Points</span><span><Ghost size={14} /> Echo Wardens</span><span><Trophy size={14} /> Bosstiary</span></div></div><div className="home-community-actions"><button onClick={onCompare}>Explorar e comparar <ChevronRight size={17} /></button><button className="secondary" onClick={() => window.dispatchEvent(new CustomEvent("tracker:open-leaderboard", { detail: { characterId } }))}><BarChart3 size={17} /> Ranking da comunidade</button><button className="secondary" onClick={() => window.dispatchEvent(new CustomEvent("tracker:open-challenges", { detail: { characterId } }))}><Trophy size={17} /> Desafios da comunidade <span className="online-badge">Beta</span></button></div></section>;
}

function Stats({dashboard,dailyKills,dailyKillsError,onDailyClick}:{dashboard:Dashboard|null;dailyKills:number|null;dailyKillsError:boolean;onDailyClick:()=>void}){
 const summary=dashboard?.summary;
 return <section className="stats-grid catalog-stats bestiary-stats-strip" aria-label="Resumo do Bestiary"><div className="stat"><span><Sparkles size={14}/>Charm Points</span><strong>{formatNumber(summary?.charm_points_earned??0)}</strong><small>{formatNumber(summary?.base_charm_points_earned??summary?.charm_points_earned??0)} base · restante por Echo</small></div><div className="stat"><span><Ghost size={14}/>Echo Wardens</span><strong>{formatNumber(summary?.echo_warden_completed??0)}</strong></div><div className="stat"><span><Check size={14}/>Completos</span><strong>{formatNumber(summary?.completed??0)}</strong></div><button type="button" className="stat daily-kills-card" onClick={onDailyClick}><span><Swords size={14}/><span className="bestiary-stat-full">Kills válidas hoje</span><span className="bestiary-stat-short">Kills hoje</span></span><strong className={dailyKillsError||dailyKills===null?'stat-status':undefined}>{dailyKillsError?'Indisponível':dailyKills===null?'—':formatNumber(dailyKills)}</strong></button></section>;
}


type CharacterGoals = { daily_valid_kills: number; weekly_valid_kills: number; configured: boolean };
type HuntPeriodMetrics = Record<'xp_gain' | 'raw_xp_gain' | 'profit', {total:number|null;known_hunts:number}>;
type EvolutionData = {
  days: Array<{ date: string; hunt_valid_kills: number; hunts: number; hunt_metrics: HuntPeriodMetrics; valid_kills: number; charm_points: number; completed: number; echo_wardens: number; boss_points: number }>;
  start: string; end: string; goals: CharacterGoals;
  summary: { hunt_valid_kills: number; hunts: number; hunt_metrics: HuntPeriodMetrics; active_days: number; goal_days: number; growth: Record<string, number> };
  week: { start: string; end: string; valid_kills: number; hunts:number; hunt_metrics:HuntPeriodMetrics };
  current: Record<string, number>; baseline: Record<string, number>; since_baseline: Record<string, number>;
  tracking_started_at: string | null; baseline_kind: string;
};

function HuntPeriodTotals({metrics,hunts}:{metrics:HuntPeriodMetrics;hunts:number}) {
 return <div className="hunt-period-totals">{([{key:'xp_gain',label:'XP obtida',unit:'XP',Icon:TrendingUp},{key:'raw_xp_gain',label:'XP raw',unit:'XP',Icon:BarChart3},{key:'profit',label:'Profit',unit:'gp',Icon:Coins}] as const).map(({key,label,unit,Icon})=>{const metric=metrics[key];return <div key={key} className={key==='profit'&&metric.total!==null&&metric.total<0?'hunt-period-loss':''}><span><Icon size={17} aria-hidden="true"/>{label}</span><strong>{metric.total===null?'—':`${formatNumber(metric.total)} ${unit}`}</strong><small>{hunts===0?'Sem hunts':metric.known_hunts===0?'Não informado':metric.known_hunts<hunts?`Parcial · ${metric.known_hunts}/${hunts} hunts`:`${hunts} ${hunts===1?'hunt':'hunts'}`}</small></div>})}</div>;
}

function EvolutionPanel({ characterId, revision, onGoals }: { characterId: number; revision: Dashboard | null; onGoals: () => void }) {
  const [days, setDays] = useState<7 | 28>(7);
  const [data, setData] = useState<EvolutionData | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [reload, setReload] = useState(0);
  const [selectedDay, setSelectedDay] = useState<string | null>(null);
  useEffect(() => {
    const update = () => setReload(value => value + 1);
    window.addEventListener("tracker:goals-changed", update);
    return () => window.removeEventListener("tracker:goals-changed", update);
  }, []);
  useEffect(() => {
    let stopped = false;
    setLoading(true); setData(null); setError(""); setSelectedDay(null);
    void api<EvolutionData>(`/characters/${characterId}/evolution?days=${days}&tz=${encodeURIComponent(Intl.DateTimeFormat().resolvedOptions().timeZone)}`)
      .then(value => { if (!stopped) setData(value); })
      .catch(err => { if (!stopped) setError(err instanceof Error ? err.message : "Falha ao carregar evolução"); })
      .finally(() => { if (!stopped) setLoading(false); });
    return () => { stopped = true; };
  }, [characterId, days, revision, reload]);
  const dateLabel = (date: string) => new Date(date + "T12:00:00").toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit" });
  const signed = (value: number) => `${value > 0 ? "+" : ""}${formatNumber(value)}`;
  const dailyGoal = data?.goals.daily_valid_kills ?? 0;
  const weeklyGoal = data?.goals.weekly_valid_kills ?? 0;
  const maximum = Math.max(dailyGoal, ...data?.days.map(day => day.hunt_valid_kills) ?? [], 1);
  const selected = data?.days.find(day => day.date === selectedDay);
  return <section className="home-card evolution-panel">
    <div className="home-card-heading"><div><p className="eyebrow">Seu ritmo, ao longo do tempo</p><h3>Metas e evolução</h3></div><button className="home-text-button" onClick={onGoals}><Trophy size={15} /> Definir metas</button></div>
    <div className="evolution-toolbar"><div className="online-segments" aria-label="Período da evolução">{([7, 28] as const).map(value => <button key={value} aria-pressed={days === value} className={days === value ? "selected" : ""} onClick={() => setDays(value)}>{value} dias</button>)}</div><span>{data && `${dateLabel(data.start)} a ${dateLabel(data.end)}`}</span></div>
    {loading && <CreatureLoading label="Carregando evolução…" />}
    {error && <div className="online-alert error" role="alert">{error}<button className="small-button" onClick={() => setReload(value => value + 1)}>Tentar novamente</button></div>}
    {data && !error && <div aria-busy={loading}>
      <div className="evolution-summary"><div><strong>{formatNumber(data.summary.hunt_valid_kills)}</strong><span>Kills válidas em hunts</span></div><div><strong>{data.summary.hunts}</strong><span>Hunts no período</span></div><div><strong>{data.summary.active_days} / {days}</strong><span>Dias com hunts</span></div><div><strong>{dailyGoal > 0 ? data.summary.goal_days : "—"}</strong><span>Dias acima da meta atual</span></div></div>
      <HuntPeriodTotals metrics={data.summary.hunt_metrics} hunts={data.summary.hunts}/>
      <div className="evolution-chart-scroll"><div className="evolution-chart" style={{ "--days": days, minWidth: days === 28 ? 560 : undefined } as React.CSSProperties} aria-label="Kills válidas por dia">
        {dailyGoal > 0 && <div className="evolution-goal-line" style={{ bottom: `${dailyGoal / maximum * 100}%` }} aria-hidden="true" />}
        {data.days.map(day => <button key={day.date} className={`evolution-day ${dailyGoal > 0 && day.hunt_valid_kills >= dailyGoal ? "goal-met" : ""} ${selectedDay === day.date ? "selected" : ""}`}
          aria-label={`${dateLabel(day.date)}: ${formatNumber(day.hunt_valid_kills)} kills válidas em ${day.hunts} hunts`} aria-pressed={selectedDay === day.date}
          title={`${dateLabel(day.date)} · ${formatNumber(day.hunt_valid_kills)} kills válidas`} onClick={() => setSelectedDay(day.date)}>
          <span className="evolution-bar" style={{ height: `${day.hunt_valid_kills > 0 ? Math.max(3, day.hunt_valid_kills / maximum * 100) : 0}%` }} />
          <span className="evolution-day-dot" />
        </button>)}
      </div></div>
      <div className="evolution-axis"><span>{dateLabel(data.start)}</span><span>{dailyGoal > 0 ? `Linha tracejada: meta de ${formatNumber(dailyGoal)} / dia` : "Selecione um dia para ver os detalhes"}</span><span>{dateLabel(data.end)}</span></div>
      {selected && <div className="evolution-day-detail" role="status"><strong>{dateLabel(selected.date)}</strong><span>{formatNumber(selected.hunt_valid_kills)} kills válidas · {selected.hunts} hunts</span><span>{signed(selected.charm_points)} Charm Points · {signed(selected.completed)} criaturas completas</span><HuntPeriodTotals metrics={selected.hunt_metrics} hunts={selected.hunts}/></div>}
      {data.summary.hunts === 0 && <p className="home-support">Sem hunts importadas neste período. O gráfico será preenchido conforme você registrar suas sessões.</p>}
      <div className="evolution-week"><div><strong>Semana atual · {dateLabel(data.week.start)} a {dateLabel(data.week.end)}</strong><span>{formatNumber(data.week.valid_kills)} kills válidas{weeklyGoal > 0 ? ` / ${formatNumber(weeklyGoal)}` : " · defina uma meta semanal"}</span></div>
        <HuntPeriodTotals metrics={data.week.hunt_metrics} hunts={data.week.hunts}/>
        {weeklyGoal > 0 && <><progress className="home-progress" max={weeklyGoal} value={Math.min(data.week.valid_kills, weeklyGoal)} aria-label="Progresso da meta semanal" /><small>{data.week.valid_kills >= weeklyGoal ? "Meta semanal atingida!" : `Faltam ${formatNumber(weeklyGoal - data.week.valid_kills)} até domingo`}</small></>}
      </div>
      <WeeklyHuntComparison characterId={characterId} revision={revision} request={api}/>
      <div className="evolution-growth"><div><p className="eyebrow">Variação registrada no período</p><strong>{signed(data.summary.growth.charm_points)} CP</strong><span>{signed(data.summary.growth.completed)} criaturas completas · {signed(data.summary.growth.boss_points)} Boss Points</span></div>
        <div><p className="eyebrow">Desde o ponto de partida</p><strong>{signed(data.since_baseline.charm_points)} CP</strong><span>{signed(data.since_baseline.completed)} criaturas completas · {signed(data.since_baseline.valid_kills)} kills válidas</span></div></div>
      <details className="evolution-method"><summary><CircleHelp size={14} /> Entenda os números</summary><p className="home-support evolution-note">Hunts são agrupadas pela data de importação no seu fuso horário, de segunda a domingo no resumo semanal. XP e profit usam os valores efetivamente importados do Hunt Analyser, descontando sobreposições já tratadas na importação. Profit é o Balance (loot menos supplies), sem recalcular preços do Market. Valores ausentes aparecem como não informados ou parciais. A variação de progresso inclui ajustes e reversões; o progresso inicial importado não conta como conquista nova.{data.tracking_started_at ? ` Histórico desde ${new Date(data.tracking_started_at).toLocaleDateString("pt-BR")}.` : " A série de progresso começa na primeira alteração registrada."}</p></details>
    </div>}
  </section>;
}

type ObjectiveItem = BestiaryItem & { has_spots: boolean };
type ObjectiveSpot = Omit<HuntPlannerSuggestion, "creatures"> & {
  creatures: Array<HuntPlannerCreature & { is_objective: boolean }>;
  objective_creatures_count: number; objective_charm_points: number; objective_remaining_kills: number;
};
type HuntObjectivesData = {
  items: ObjectiveItem[]; spots: ObjectiveSpot[];
  summary: { saved: number; active: number; completed: number; remaining_kills: number; charm_points: number; without_spots: number };
};

function useHuntObjectives(characterId: number, revision: Dashboard | null, version: number) {
  const [data, setData] = useState<HuntObjectivesData | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [reload, setReload] = useState(0);
  useEffect(() => {
    let stopped = false;
    setLoading(true); setError("");
    void api<HuntObjectivesData>(`/characters/${characterId}/hunt-objectives`).then(value => { if (!stopped) setData(value); })
      .catch(err => { if (!stopped) setError(err instanceof Error ? err.message : "Falha ao carregar objetivos"); })
      .finally(() => { if (!stopped) setLoading(false); });
    return () => { stopped = true; };
  }, [characterId, revision, version, reload]);
  return { data, error, loading, retry: () => setReload(value => value + 1) };
}

function HuntObjectivesPreview({ characterId, revision, version, onOpen, onCatalog, onPlan }: {
  characterId: number; revision: Dashboard | null; version: number; onOpen: () => void; onCatalog: () => void; onPlan: (item: BestiaryItem) => void;
}) {
  const { data, error, loading, retry } = useHuntObjectives(characterId, revision, version);
  const pending = data?.items.filter(item => !item.completed).sort((a, b) => a.remaining_kills - b.remaining_kills).slice(0, 3) ?? [];
  return <section className="home-card objective-preview">
    <div className="home-card-heading"><div><p className="eyebrow">Sua próxima sessão</p><h3><Target size={18} /> Objetivos de hunt</h3></div><button className="home-text-button" onClick={onOpen}>Abrir planejamento <MapPin size={15} /></button></div>
    {loading && !data && <CreatureLoading label="Carregando objetivos…" />}
    {error && <div className="online-alert error" role="alert">{error}<button className="small-button" onClick={retry}>Tentar novamente</button></div>}
    {data && !error && (data.items.length === 0 ? <div className="objective-empty-inline"><Star size={22} /><p>Marque a estrela de uma criatura para planejar o que completar na próxima hunt.</p><button className="small-button" onClick={onCatalog}>Escolher criaturas</button></div> : <>
      <div className="objective-preview-stats"><span><Star size={14} /> {data.summary.active} pendentes</span><span><Check size={14} /> {data.summary.completed} completos</span><span><Sparkles size={14} /> {formatNumber(data.summary.charm_points)} CP ao completar</span></div>
      {pending.length > 0 ? <div className="home-targets">{pending.map(item => <button className="home-target" key={item.creature_id} onClick={() => onPlan(item)}><div className="home-target-top"><CreatureAvatar item={item} size="sm" /><div><strong>{item.name}</strong><span>{formatNumber(item.remaining_kills)} kills restantes</span></div></div><ProgressBar value={item.progress_percent} stages={stagesFor(item)} /><small>+{item.charm_points} CP · {item.has_spots ? "Ver locais de hunt" : "Sem spot cadastrado"}</small></button>)}</div> : <p className="home-support">Todos os seus objetivos estão completos. Escolha novas criaturas para continuar.</p>}
      {data.spots[0]?.objective_creatures_count > 1 && <button className="objective-combo" onClick={onOpen}><MapPin size={18} /><span><strong>{data.spots[0].name}</strong><small>{data.spots[0].objective_creatures_count} objetivos podem avançar juntos neste local</small></span></button>}
    </>)}
  </section>;
}

function HuntObjectivesDialog({ characterId, characterName, revision, version, busy, onFavorite, onPlan, onCatalog, onClose, initialTab = "recommendations" }: {
  characterId: number; characterName: string; revision: Dashboard | null; version: number; busy: boolean; initialTab?: "recommendations" | "creatures" | "weekly";
  onFavorite: (item: BestiaryItem) => void; onPlan: (item: BestiaryItem) => void; onCatalog: () => void; onClose: () => void;
}) {
  const { data, loading, error, retry } = useHuntObjectives(characterId, revision, version);
  const [tab, setTab] = useState<"recommendations" | "creatures" | "spots" | "weekly">(initialTab);
  const [status, setStatus] = useState("pending");
  const [query, setQuery] = useState("");
  const items = data?.items.filter(item => (status === "all" || (status === "completed" ? item.completed : !item.completed)) && item.name.toLocaleLowerCase("pt-BR").includes(query.toLocaleLowerCase("pt-BR")))
    .sort((a, b) => Number(a.completed) - Number(b.completed) || a.remaining_kills - b.remaining_kills || a.name.localeCompare(b.name)) ?? [];
  return <Dialog title={`Objetivos de hunt · ${characterName}`} onClose={() => { if (!busy) onClose(); }}>
    <div className="dialog-stack">
      {tab !== "weekly" && tab !== "recommendations" && <div className="objective-dialog-intro"><span className="home-symbol"><Target size={27} /></span><div><h4>Escolha o que quer completar</h4><p>Salve criaturas, acompanhe o progresso e encontre respawns que reúnem seus objetivos.</p></div></div>}
      {tab !== "weekly" && tab !== "recommendations" && data && <div className="objective-summary"><div><strong>{data.summary.active}</strong><span>Objetivos pendentes</span></div><div><strong>{formatNumber(data.summary.remaining_kills)}</strong><span>Kills restantes</span></div><div><strong>{formatNumber(data.summary.charm_points)}</strong><span>CP ao completar objetivos</span></div></div>}
      <div className="objective-navigation"><nav className="online-segments" aria-label="Visões dos objetivos"><button aria-pressed={tab === "recommendations"} className={tab === "recommendations" ? "selected" : ""} onClick={() => setTab("recommendations")}><Sparkles size={15} /> Para você</button><button aria-pressed={tab === "creatures"} className={tab === "creatures" ? "selected" : ""} onClick={() => setTab("creatures")}><Star size={15} /> Criaturas</button><button aria-pressed={tab === "spots"} className={tab === "spots" ? "selected" : ""} onClick={() => setTab("spots")}><MapPin size={15} /> Hunts em conjunto</button><button aria-pressed={tab === "weekly"} className={tab === "weekly" ? "selected" : ""} onClick={() => setTab("weekly")}><Target size={15} /> Weekly tasks</button></nav>{tab !== "weekly" && tab !== "recommendations" && <button className="small-button" onClick={onCatalog}><Search size={14} /> Adicionar criaturas</button>}</div>
      {tab === "recommendations" && <PersonalizedHunts key={characterId} characterId={characterId} request={api} onPlan={onPlan} avatar={item => <CreatureAvatar item={item} size="sm" />} />}
      {tab === "weekly" && <WeeklyHuntPlanner key={characterId} characterId={characterId} request={api} onPlan={onPlan} avatar={item => <CreatureAvatar item={item} size="sm" />} />}
      {tab !== "weekly" && tab !== "recommendations" && loading && <CreatureLoading label="Atualizando objetivos…" />}
      {tab !== "weekly" && tab !== "recommendations" && error && <div className="online-alert error" role="alert">{error}<button className="small-button" onClick={retry}>Tentar novamente</button></div>}
      {tab !== "weekly" && tab !== "recommendations" && data && !error && (data.items.length === 0 ? <div className="change-empty"><Star size={30} /><h4>Sua lista de objetivos está vazia</h4><p>Use a estrela no catálogo ou no card de uma criatura para salvá-la aqui.</p><button onClick={onCatalog}>Escolher criaturas</button></div> : tab === "creatures" ? <>
        <div className="objective-filters"><input type="search" aria-label="Buscar nos objetivos" placeholder="Buscar nos seus objetivos" value={query} onChange={event => setQuery(event.target.value)} /><select aria-label="Status dos objetivos" value={status} onChange={event => setStatus(event.target.value)}><option value="pending">Pendentes ({data.summary.active})</option><option value="completed">Completos ({data.summary.completed})</option><option value="all">Todos ({data.summary.saved})</option></select></div>
        <div className="objective-list">{items.map(item => <article className={`objective-item ${item.completed ? "completed" : ""}`} key={item.creature_id}>
          <button className="creature-avatar-trigger" aria-label={`Ver detalhes de ${item.name}`} onClick={() => onPlan(item)}><CreatureAvatar item={item} /></button>
          <div><button className="creature-link" onClick={() => onPlan(item)}>{item.name}</button><p>{item.completed ? "Bestiary completo" : `Faltam ${formatNumber(item.remaining_kills)} kills · +${item.charm_points} CP`}</p><ProgressBar value={item.progress_percent} stages={stagesFor(item)} /><small>{formatNumber(item.kills)} / {formatNumber(item.kills_required)}{!item.completed && !item.has_spots ? " · Sem spot cadastrado na base" : ""}</small></div>
          <button className="objective-star saved" disabled={busy || loading} aria-label={`Remover ${item.name} dos objetivos`} title="Remover dos objetivos" aria-pressed={true} onClick={() => onFavorite(item)}><Star size={19} fill="currentColor" /></button>
        </article>)}</div>
        {items.length === 0 && <p className="home-support">Nenhuma criatura corresponde a este filtro. Os objetivos completos continuam na opção “Completos”.</p>}
      </> : <>
        <p className="home-support">Locais da base curada, ordenados pela quantidade de objetivos pendentes no mesmo respawn. Os pontos são do Bestiary e dependem de completar as criaturas.</p>
        {data.summary.without_spots > 0 && <p className="objective-no-spots"><CircleHelp size={16} /> {data.summary.without_spots} objetivos ainda não têm spot cadastrado. Nenhum local genérico foi acrescentado.</p>}
        {data.spots.length === 0 ? <div className="change-empty"><MapPin size={28} /><p>{data.summary.active > 0 ? "Ainda não há locais cadastrados para seus objetivos pendentes." : "Escolha novos objetivos pendentes para receber sugestões."}</p></div> : <div className="planner-list">{data.spots.map(spot => <article className="planner-card objective-spot" key={spot.slug}>
          <div className="planner-card-head"><div><p className="eyebrow">{spot.objective_creatures_count > 1 ? "Avance em conjunto" : "Local para seu objetivo"}</p><h3>{spot.name}</h3></div><span className={`confidence-pill ${spot.confidence}`}>Confiança {spot.confidence}</span></div>
          <div className="planner-meta"><span><MapPin size={14} /> {spot.location}</span><span>Nível {spot.recommended_level}</span><span><Target size={14} /> {spot.objective_creatures_count} objetivos</span><span>+{spot.objective_charm_points} CP dos objetivos</span></div>
          <MapSpotButton slug={spot.slug} mapped={spot.map_point}/><QuestAccessBadge spotSlug={spot.slug}/><p className="planner-notes">{spot.access_notes}</p>
          <div className="objective-spot-creatures">{spot.creatures.map(creature => <button key={creature.creature_id} className={creature.is_objective ? "is-objective" : ""} onClick={() => onPlan(creature)}><CreatureAvatar item={creature} size="sm" /><span><strong>{creature.name}{creature.is_objective && <Star size={11} fill="currentColor" />}</strong><small>{creature.completed ? "Completo" : `Faltam ${formatNumber(creature.remaining_kills)}`} · respawn {creature.density}</small></span></button>)}</div>
          <p className="home-support">Incluindo as outras criaturas pendentes deste local: até {formatNumber(spot.useful_charm_points)} CP ao completar. Esses pontos podem se repetir entre os locais sugeridos.</p>
          <details className="evolution-method"><summary>Referência do local</summary><p className="home-support">{spot.source}</p>{spot.missing_from_catalog.length > 0 && <p className="home-support">Fora do catálogo: {spot.missing_from_catalog.join(", ")}.</p>}</details>
        </article>)}</div>}
      </>)}
    </div>
  </Dialog>;
}

function DailyKillsDialog({ characterId, onClose }: { characterId: number; onClose: () => void }) {
  const [tab, setTab] = useState("goal");
  const [data, setData] = useState<{ significant_kills: number; creatures: Array<{ creature_id: number; name: string; kills: number }> } | null>(null);
  const [error, setError] = useState("");
  const storageKey = `bestiary-daily-goal:${characterId}`;
  const [goal, setGoal] = useState("");
  const [weeklyGoal, setWeeklyGoal] = useState("");
  const [goalsLoaded, setGoalsLoaded] = useState(false);
  const [saving, setSaving] = useState(false);
  const [legacyGoal, setLegacyGoal] = useState(false);
  const [saved, setSaved] = useState(false);
  useEffect(() => {
    let stopped = false;
    void api<CharacterGoals>(`/characters/${characterId}/goals`).then(value => {
      if (stopped) return;
      const local = Number(localStorage.getItem(storageKey) ?? 0);
      const migrate = !value.configured && Number.isSafeInteger(local) && local > 0 && local <= 1_000_000_000;
      setGoal(String(migrate ? local : value.daily_valid_kills || ""));
      setWeeklyGoal(String(value.weekly_valid_kills || ""));
      setLegacyGoal(migrate); setGoalsLoaded(true);
    }).catch(err => { if (!stopped) setError(err instanceof Error ? err.message : "Falha ao carregar metas"); });
    return () => { stopped = true; };
  }, [characterId]);
  useEffect(() => {
    let cancelled = false;
    const now = new Date();
    const day = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
    void api<NonNullable<typeof data>>(`/characters/${characterId}/hunt-analyser/daily-kills?day=${day}&tz=${encodeURIComponent(Intl.DateTimeFormat().resolvedOptions().timeZone)}`)
      .then(result => { if (!cancelled) setData(result); })
      .catch(err => { if (!cancelled) setError(err instanceof Error ? err.message : "Falha ao carregar"); });
    return () => { cancelled = true; };
  }, [characterId]);
  const target = Number(goal);
  const validGoal = Number.isSafeInteger(target) && target > 0;
  const weeklyTarget = Number(weeklyGoal);
  const canSave = goalsLoaded && Number.isSafeInteger(target) && target >= 0 && target <= 1_000_000_000 && Number.isSafeInteger(weeklyTarget) && weeklyTarget >= 0 && weeklyTarget <= 1_000_000_000;
  const total = data?.significant_kills ?? 0;
  const goalRatio = validGoal && data ? Math.min(total / target, 1) : null;
  const goalTone = goalRatio === null ? "" : goalRatio >= 1 ? "goal-complete" : goalRatio >= 0.5 ? "goal-midway" : "goal-start";
  return <Dialog title="Kills válidas de hoje" onClose={() => { if (!saving) onClose(); }} className={`daily-goal-dialog ${goalTone}`}><div className="dialog-stack wide">
    <div className="dialog-actions" role="tablist" aria-label="Kills diárias">
      <button type="button" role="tab" aria-selected={tab === "goal"} onClick={() => setTab("goal")}><Trophy size={16} /> Metas</button>
      <button type="button" role="tab" aria-selected={tab === "creatures"} onClick={() => setTab("creatures")}><Swords size={16} /> Por criatura</button>
    </div>
    {error && <p className="form-error">{error}</p>}
    {!data && !error && <CreatureLoading label="Carregando…" />}
    {tab === "goal" && <div role="tabpanel" className="dialog-stack">
      <label className="field-label" htmlFor="daily-kill-goal">Meta de kills válidas por dia</label>
      <input id="daily-kill-goal" type="number" min="0" max="1000000000" step="1" disabled={!goalsLoaded || saving} value={goal} onChange={event => { setGoal(event.target.value); setSaved(false); }} />
      <label className="field-label" htmlFor="weekly-kill-goal">Meta de kills válidas por semana</label>
      <input id="weekly-kill-goal" type="number" min="0" max="1000000000" step="1" disabled={!goalsLoaded || saving} value={weeklyGoal} onChange={event => { setWeeklyGoal(event.target.value); setSaved(false); }} />
      <p className="home-support">A semana vai de segunda a domingo. Use zero ou deixe em branco para desativar uma meta. As metas ficam salvas para este personagem.</p>
      {legacyGoal && !saved && <p className="home-support">Encontramos sua meta antiga neste navegador. Salve para disponibilizá-la também nos outros dispositivos.</p>}
      <button type="button" disabled={!canSave || saving} onClick={async () => {
        setSaving(true); setError("");
        try {
          await api<CharacterGoals>(`/characters/${characterId}/goals`, { method: "PATCH", body: JSON.stringify({ daily_valid_kills: target, weekly_valid_kills: weeklyTarget }) });
          setSaved(true); setLegacyGoal(false);
          try { localStorage.removeItem(storageKey); } catch { /* server goals are already saved */ }
          window.dispatchEvent(new Event("tracker:goals-changed"));
        } catch (err) { setError(err instanceof Error ? err.message : "Não foi possível salvar as metas"); }
        finally { setSaving(false); }
      }}><Check size={16} />{saving ? "Salvando…" : "Salvar metas"}</button>
      {saved && <p className="form-success" role="status">Metas salvas para este personagem.</p>}
      <p className="home-support">Sequência diária: a primeira meta inicia o registro de hoje. Alterações posteriores valem no dia seguinte, no horário de São Paulo, preservando as metas dos dias anteriores.</p>
      {data && <><strong>{formatNumber(total)} kills válidas hoje{validGoal ? ` / ${formatNumber(target)}` : ""}</strong>
        {validGoal && <><progress className="daily-goal-progress" value={Math.min(total, target)} max={target} aria-label="Progresso da meta diária" />
          <span>{Math.min(100, Math.round(total / target * 100))}% · {total >= target ? "Meta atingida" : `Faltam ${formatNumber(target - total)} kills`}</span></>}
      </>}
    </div>}
    {tab === "creatures" && data && <div role="tabpanel">
      <strong>Total: {formatNumber(total)} kills válidas · {data.creatures.length} criaturas</strong>
      {!data.creatures.length && <p>Nenhuma kill válida nas hunts importadas hoje.</p>}
      <div className="preview-list">{data.creatures.map(row => <div className="preview-row" key={row.creature_id}><strong>{row.name}</strong><span>{formatNumber(row.kills)} kills válidas</span></div>)}</div>
    </div>}
  </div></Dialog>;
}

function BosstiaryStats({ dashboard }: { dashboard: BosstiaryDashboard | null }) {
  const summary = dashboard?.summary;
  const completion = completionPercent(summary?.completed ?? 0, summary?.total ?? 0);
  const killPercent = killProgressPercent(summary?.kills_earned ?? 0, summary?.kills_total ?? 0);
  const items = [
    ["Boss Points", `${formatNumber(summary?.boss_points_earned ?? 0)} / ${formatNumber(summary?.boss_points_total ?? 0)}`],
    ["Completos", summary?.completed ?? 0],
    ["Em andamento", summary?.in_progress ?? 0],
    ["Progresso", `${completion}%`],
  ];

  return (
    <>
      <section className="stats-grid catalog-stats">
        {items.map(([label, value]) => (
          <div className="stat" key={label}>
            <span>{label}</span>
            <strong>{typeof value === "number" ? formatNumber(value) : value}</strong>
          </div>
        ))}
      </section>
      <details className="boss-overview-details"><summary><BarChart3 size={16}/>Progresso geral do Bosstiary</summary><article className="overall-card compact-overall">
        <div>
          <p className="eyebrow">Todo o Bosstiary</p>
          <h3>{completion}% completo</h3>
          <span>
            {formatNumber(summary?.completed ?? 0)} / {formatNumber(summary?.total ?? 0)} bosses completos
          </span>
        </div>
        <div className="overall-bars">
          <LabeledBar label="Bosses" value={completion} />
          <LabeledBar label="Kills válidas" value={killPercent} />
          <LabeledBar
            label="Boss Points"
            value={completionPercent(summary?.boss_points_earned ?? 0, summary?.boss_points_total ?? 0)}
          />
        </div>
      </article></details>
    </>
  );
}

function PriorityModal({ dashboard, onClose, onSelect }: { dashboard: Dashboard | null; onClose: () => void; onSelect: (id: number) => void }) {
  return (
    <Dialog title="Próximos de completar" onClose={onClose}>
      <PriorityList dashboard={dashboard} limit={10} showHeading={false} onSelect={onSelect} />
    </Dialog>
  );
}

function ExportDialog({ text, fileName, onClose }: { text: string; fileName: string; onClose: () => void }) {
  const [status, setStatus] = useState("");

  async function copyToClipboard() {
    try {
      await navigator.clipboard.writeText(text);
      setStatus("JSON copiado para a área de transferência.");
    } catch {
      setStatus("Não foi possível copiar automaticamente. Selecione o texto e copie manualmente.");
    }
  }

  function downloadJson() {
    const blob = new Blob([text], { type: "application/json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = fileName;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    setStatus(`Arquivo preparado: ${fileName}`);
  }

  return (
    <Dialog title="Exportar ficha completa em JSON" onClose={onClose}>
      <div className="dialog-stack technical-export">
        <TechnicalPreview text={text}/>
        <div className="dialog-actions">
          <button type="button" className="secondary" onClick={copyToClipboard}>
            <Copy size={16} />
            Copiar texto
          </button>
          <button type="button" onClick={downloadJson}>
            <Download size={16} />
            Baixar .json
          </button>
        </div>
        <details className="technical-json"><summary><FileText size={15}/> Ver conteúdo JSON</summary><textarea className="export-textarea" readOnly value={text} aria-label="JSON exportado"/></details>
        <details className="technical-json"><summary>Sobre este arquivo</summary><p>Inclui o perfil, progresso, quests, acessos e planejamentos cadastrados. Não inclui logs brutos de hunts. Consulte o campo scope para os limites de reimportação.</p><small className="technical-filename">{fileName}</small></details>
        {status && <p className="muted compact-empty">{status}</p>}
      </div>
    </Dialog>
  );
}

function StaminaDialog({onClose,characterId,characterName}:{onClose:()=>void;characterId:number|null;characterName:string}){
 return <Dialog title="Stamina" onClose={onClose}>{characterId?<><CharacterStamina key={characterId} characterId={characterId} name={characterName} request={api}/><details><summary>Calculadora e alarme local (opcional)</summary><StaminaCalculator/></details></>:<StaminaCalculator/>}</Dialog>;
}

function PriorityList({
  dashboard,
  limit = 10,
  showHeading = true,
  onSelect,
}: {
  dashboard: Dashboard | null;
  limit?: number;
  showHeading?: boolean;
  onSelect: (id: number) => void;
}) {
  const rows = dashboard?.priority ?? [];
  return (
    <section className="priority modal-priority">
      {showHeading && (
        <div className="section-heading">
          <Swords size={18} />
          <h3>Próximos de completar</h3>
        </div>
      )}
      {rows.length === 0 ? (
        <p className="empty">Sem criaturas em andamento para priorizar.</p>
      ) : (
        <div className="priority-list">
          {rows.slice(0, limit).map((item) => (
            <article className="priority-item" key={item.creature_id}>
              <div className="priority-top">
                <CreatureAvatar item={item} size="sm" />
                <div>
                  <button type="button" className="creature-link" onClick={() => onSelect(item.creature_id)}>{item.name}</button>
                  <span>
                    {formatNumber(item.kills)} / {formatNumber(item.kills_required)}
                  </span>
                </div>
              </div>
              <ProgressBar value={item.progress_percent} stages={stagesFor(item)} />
              <small>
                faltam {formatNumber(item.remaining_kills)} · +{item.charm_points} Charm · {item.kills_per_charm} kills/CP
              </small>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}

function ClassProgressView({
  overall,
  rows,
  onSelectClass,
}: {
  overall: Omit<ClassProgress, "name">;
  rows: ClassProgress[];
  onSelectClass: (name: string) => void;
}) {
  const overallCompletion = completionPercent(overall.completed, overall.total);
  const stagePercent = completionPercent(overall.stageEarned, overall.stageTotal);
  const charmPercent = completionPercent(overall.charmEarned, overall.charmTotal);
  const killsPercent = killProgressPercent(overall.killsEarned, overall.killsTotal);

  return (
    <section className="class-progress-view">
      <article className="overall-card">
        <div>
          <p className="eyebrow">Todo o Bestiary</p>
          <h3>{overallCompletion}% completo</h3>
          <span>
            {formatNumber(overall.completed)} / {formatNumber(overall.total)} criaturas completas
          </span>
        </div>
        <div className="overall-metrics">
          <Metric label="Progresso médio" value={`${overall.averageProgress}%`} />
          <Metric label="Kills válidas" value={`${formatNumber(overall.killsEarned)} / ${formatNumber(overall.killsTotal)}`} />
          <Metric label="Estágios" value={`${formatNumber(overall.stageEarned)} / ${formatNumber(overall.stageTotal)}`} />
          <Metric label="Charm Points" value={`${formatNumber(overall.charmEarned)} / ${formatNumber(overall.charmTotal)}`} />
        </div>
        <div className="overall-bars">
          <LabeledBar label="Criaturas" value={overallCompletion} />
          <LabeledBar label="Kills válidas" value={killsPercent} />
          <LabeledBar label="Estágios" value={stagePercent} />
          <LabeledBar label="Charm" value={charmPercent} />
        </div>
      </article>

      <section className="class-grid">
        {rows.map((row) => (
          <button type="button" className="class-card" key={row.name} onClick={() => onSelectClass(row.name)}>
            <div className="class-card-top">
              <div className={`class-symbol ${classTone(row.name)}`}>
                <ClassIcon value={row.name} size={22} />
              </div>
              <div>
                <strong>{row.name}</strong>
                <span>
                  {formatNumber(row.completed)} / {formatNumber(row.total)} completas
                </span>
              </div>
            </div>
            <LabeledBar label="Progresso médio" value={row.averageProgress} />
            <LabeledBar label="Kills válidas" value={killProgressPercent(row.killsEarned, row.killsTotal)} />
            <div className="class-card-stats">
              <span>{row.inProgress} em andamento</span>
              <span>{row.notStarted} não iniciadas</span>
              <span>
                {formatNumber(row.killsEarned)} / {formatNumber(row.killsTotal)} kills
              </span>
              <span>{formatNumber(row.charmEarned)} CP</span>
              <span>
                {formatNumber(row.stageEarned)} / {formatNumber(row.stageTotal)} estágios
              </span>
            </div>
          </button>
        ))}
      </section>
    </section>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function LabeledBar({ label, value }: { label: string; value: number }) {
  return (
    <div className="labeled-bar">
      <div>
        <span>{label}</span>
        <strong>{Math.min(Math.max(value, 0), 100).toFixed(value % 1 === 0 ? 0 : 1)}%</strong>
      </div>
      <ProgressBar value={value} />
    </div>
  );
}

function CreatureTable({
  rows,
  totalRows,
  currentPage,
  totalPages,
  pageSize,
  sortState,
  onPageChange,
  onPageSizeChange,
  onSortChange,
  onManualUpdate,
  onPlan,
  favoriteIds, favoriteBusy, canFavorite, onFavorite,
}: {
  rows: BestiaryItem[];
  totalRows: number;
  currentPage: number;
  totalPages: number;
  pageSize: number;
  sortState: SortState;
  onPageChange: (page: number) => void;
  onPageSizeChange: (pageSize: number) => void;
  onSortChange: (sort: SortState) => void;
  onManualUpdate: (item: BestiaryItem) => void;
  onPlan: (item: BestiaryItem) => void;
  favoriteIds: ReadonlySet<number>; favoriteBusy: number | null; canFavorite: boolean; onFavorite: (item: BestiaryItem) => void;
}) {
  const [layout, setLayout] = useState<"icons" | "list">(() => {
    try { return localStorage.getItem("tracker:bestiary-layout") === "icons" ? "icons" : "list"; } catch { return "list"; }
  });
  const catalogRef=useRef<HTMLElement>(null);
  function changeBottomPage(page:number){onPageChange(page);requestAnimationFrame(()=>catalogRef.current?.scrollIntoView({block:'start',behavior:'instant'}))}
  function chooseLayout(value: "icons" | "list") {
    setLayout(value);
    try { localStorage.setItem("tracker:bestiary-layout", value); } catch { /* Keep the in-session preference. */ }
  }
  function toggleSort(key: SortKey) {
    onSortChange({
      key,
      direction: sortState.key === key && sortState.direction === "asc" ? "desc" : "asc",
    });
  }

  return (
    <section ref={catalogRef} aria-label="Catálogo do Bestiary" className={`table-wrap bestiary-catalog layout-${layout}`}>
      <div className="table-meta">
        <div className="bestiary-display-controls"><span>{formatNumber(totalRows)} criaturas<span className="catalog-result-detail"> encontradas</span></span><div className="bestiary-layout-toggle" role="group" aria-label="Visualização do Bestiary"><button type="button" aria-pressed={layout === "icons"} onClick={() => chooseLayout("icons")}><LayoutGrid size={15} /> Ícones</button><button type="button" aria-pressed={layout === "list"} onClick={() => chooseLayout("list")}><List size={16} /> Lista</button></div></div>
        <BestiaryPager page={currentPage} pages={totalPages} size={pageSize} onPage={onPageChange} onSize={onPageSizeChange}/>
      </div>
      {layout === "icons" ? <><BestiaryGrid rows={rows} avatar={item => <CreatureAvatar item={item} />} progress={item => <ProgressBar value={item.progress_percent} stages={stagesFor(item)} />} onPlan={onPlan} onEdit={onManualUpdate} onFavorite={onFavorite} favoriteIds={favoriteIds} favoriteBusy={favoriteBusy} canFavorite={canFavorite} echoPoints={echoWardenPoints} /></> : <table className="bestiary-progress-table" aria-label="Progresso das criaturas">
        <thead>
          <tr>
            <SortableTh label="Criatura" sortKey="name" sortState={sortState} onSort={toggleSort} />
            
            <SortableTh label="Progresso" sortKey="progress" sortState={sortState} onSort={toggleSort} />
            <SortableTh label="Restante" sortKey="remaining" sortState={sortState} onSort={toggleSort} />
            <SortableTh label="Charm" sortKey="charm" sortState={sortState} onSort={toggleSort} />
            
          </tr>
        </thead>
        <tbody>
          {rows.map((item) => (
            <tr key={item.creature_id} className={item.completed?"catalog-row-complete":item.kills>0?"catalog-row-progress":"catalog-row-pending"}>
              <td>
                <div className="creature-name">
                  <div className="bestiary-row-tools"><button type="button" className={`objective-star ${favoriteIds.has(item.creature_id) ? "saved" : ""}`} disabled={!canFavorite || favoriteBusy !== null}
                    aria-pressed={favoriteIds.has(item.creature_id)} aria-label={`${favoriteIds.has(item.creature_id) ? "Remover" : "Adicionar"} ${item.name} ${favoriteIds.has(item.creature_id) ? "dos" : "aos"} objetivos`}
                    title={!canFavorite ? "Selecione um personagem para salvar objetivos" : favoriteIds.has(item.creature_id) ? "Remover dos objetivos" : "Adicionar aos objetivos"}
                    onClick={() => onFavorite(item)}><Star size={18} fill={favoriteIds.has(item.creature_id) ? "currentColor" : "none"} /></button><button type="button" className="bestiary-edit-button secondary" onClick={()=>onManualUpdate(item)} aria-label={`Editar kills, Echo Warden e Animus Mastery de ${item.name}`} title="Editar progresso"><Pencil size={17}/></button></div>
                  <button type="button" className="creature-avatar-trigger" onClick={() => onPlan(item)} aria-label={`Ver detalhes de ${item.name}`}><CreatureAvatar item={item} /></button>
                  <div className="bestiary-row-copy">
                    <div className="bestiary-creature-heading"><button type="button" className="creature-link" onClick={() => onPlan(item)}>
                      {item.name}
                    </button><BestiaryIndicators item={item}/></div>
                    <span className="bestiary-card-taxonomy">
                      <ClassBadge value={item.bestiary_class} /> <DifficultyBadge value={item.difficulty} />
                    </span>{item.completed&&<span className="bestiary-complete-seal"><Check size={12}/>Completo</span>}
                  </div>
                </div>
              </td>
              <td>
                <div className="progress-cell">
                  <ProgressBar value={item.progress_percent} stages={stagesFor(item)} />
                  <div className="bestiary-inline-values"><span>{formatNumber(item.kills)} / {formatNumber(item.kills_required)}</span><span className="bestiary-inline-charm"><Sparkles size={12}/>{formatNumber(item.charm_points)} CP{item.echo_warden_completed&&<small>+{item.echo_warden_charm_points??echoWardenPoints(item)}</small>}</span></div>
                  <span className="bestiary-mobile-remaining">{item.completed?null:`Faltam ${formatNumber(item.remaining_kills)} kills`}</span>
                  <span className="bestiary-full-stage"><StageSummary item={item}/></span>
                </div>
              </td>
              <td className="catalog-number-cell" data-label="Restante">{formatNumber(item.remaining_kills)}</td>
              <td className="catalog-number-cell" data-label="Charm">
                <div className="charm-cell">
                  <strong>{formatNumber(item.charm_points)}</strong>
                  {item.echo_warden_completed && <span>+{item.echo_warden_charm_points ?? echoWardenPoints(item)}</span>}
                </div>
              </td>
              
            </tr>
          ))}
        </tbody>
      </table>}
      {layout==="list"&&!rows.length&&<div className="bestiary-grid-empty" role="status"><Ghost size={28}/><h3>Nenhuma criatura encontrada</h3><p>Experimente ajustar a busca ou os filtros.</p></div>}
      <BestiaryPager bottom page={currentPage} pages={totalPages} size={pageSize} onPage={changeBottomPage} onSize={onPageSizeChange}/>
    </section>
  );
}

function BossDetailDialog({ detail, onClose, onManualUpdate, favorite, favoriteDisabled, onFavorite }: {detail: BosstiaryItem; onClose: () => void; onManualUpdate: (item: BosstiaryItem) => void; favorite: boolean; favoriteDisabled: boolean; onFavorite: (item: BosstiaryItem) => void}) {
  const [tab,setTab]=useState("summary");
  useEffect(()=>setTab("summary"),[detail.boss_id]);
  return <Dialog title={detail.name} onClose={onClose} className="boss-details-dialog" footer={<button type="button" className="secondary" onClick={() => {onClose();onManualUpdate(detail)}}>Atualizar kills</button>}><div className="dialog-stack"><div className="boss-detail-summary"><BossAvatar item={detail}/><div><span className={`class-badge ${bossCategoryTone(detail.category)}`}>{detail.category}</span><p>{formatNumber(detail.kills)} / {formatNumber(detail.kills_required)} kills · {detail.boss_points_earned}/{detail.boss_points_total} Boss Points</p><ProgressBar value={detail.progress_percent} stages={bossStagesFor(detail)}/></div></div><DetailSections label="Detalhes do boss" tabs={[{id:'summary',label:'Resumo',icon:<Trophy size={17}/>},{id:'access',label:'Acessos',icon:<MapPin size={17}/>},{id:'combat',label:'Combate',icon:<Swords size={17}/>},{id:'drops',label:'Drops e raros',icon:<Gem size={17}/>}]} value={tab} onChange={setTab}>
 {tab==='drops'?<CreatureDrops key={detail.boss_id} creatureId={detail.boss_id} kind="boss" load={loadBossDrops} base={API_BASE}/>:<>
 {tab==='summary'&&<><button type="button" className={`objective-save-button ${favorite ? "saved" : ""}`} aria-pressed={favorite} disabled={favoriteDisabled} onClick={() => onFavorite(detail)}><Star size={17} fill={favorite ? "currentColor" : "none"}/>{favorite ? "Salvo nos objetivos de bosses" : "Adicionar aos objetivos de bosses"}</button><details className="boss-stage-disclosure"><summary>Estágios e Boss Points</summary><div className="boss-stage-grid">{[1,2,3].map(stage => {const goal = [detail.stage_1_kills,detail.stage_2_kills,detail.stage_3_kills][stage-1];const points = [detail.stage_1_points,detail.stage_2_points,detail.stage_3_points][stage-1];return <div key={stage} className={detail.kills >= goal ? "earned" : ""}><strong>Estágio {stage} {detail.kills >= goal && <Check size={14}/>}</strong><span>{goal} kills</span><span>+{points} BP</span></div>})}</div></details></>}
 {tab==='access'&&<BossPersonalAccess boss={detail} onNavigate={onClose}/>}
 <BossDetails bossId={detail.boss_id} load={loadBossReference} section={tab==='combat'?'strategy':tab==='access'?'access':'summary'}/>
 </>}
 </DetailSections></div></Dialog>;
}

function BossTable({
  rows: catalogRows,
  currentPage: requestedPage,
  character,
  pageSize,
  sortState,
  onPageChange,
  onPageSizeChange,
  onSortChange,
  onManualUpdate, onDetails, favoriteIds, onFavorite, favoriteDisabled,
}: {
  rows: BosstiaryItem[];
  character: Character|null;
  currentPage: number;
  pageSize: number;
  sortState: SortState;
  onPageChange: (page: number) => void;
  onPageSizeChange: (pageSize: number) => void;
  onSortChange: (sort: SortState) => void;
  onManualUpdate: (item: BosstiaryItem) => void;
  onDetails: (item: BosstiaryItem) => void; favoriteIds: ReadonlySet<number>; onFavorite: (item: BosstiaryItem) => void; favoriteDisabled: boolean;
}) {
  const questAccess=useQuestAccess();
  const [personalFilter,setPersonalFilter]=useState('all');
  const questData=!questAccess.loading&&!questAccess.error&&questAccess.data?.character.id===character?.id?questAccess.data:null;
  useEffect(()=>onPageChange(1),[questData,character?.level,onPageChange]);
  const assessment=(boss:BosstiaryItem)=>bossReadiness(boss,character,questData);
  const counts:Record<string,number>={all:catalogRows.length};
  for(const boss of catalogRows){const key=assessment(boss).status;counts[key]=(counts[key]??0)+1;}
  const rows=personalFilter==='all'?catalogRows:catalogRows.filter(boss=>assessment(boss).status===personalFilter);
  const totalRows=rows.length,totalPages=Math.max(1,Math.ceil(totalRows/pageSize)),currentPage=Math.min(requestedPage,totalPages);
  const pageRows=rows.slice((currentPage-1)*pageSize,currentPage*pageSize);
  const [layout, setLayout] = useState(() => { try { return localStorage.getItem("tracker:bosstiary-layout") === "icons" ? "icons" : "list"; } catch { return "list"; } });
  function changeLayout(value: string) { setLayout(value); try { localStorage.setItem("tracker:bosstiary-layout", value); } catch {} }
  function toggleSort(key: SortKey) {
    onSortChange({
      key,
      direction: sortState.key === key && sortState.direction === "asc" ? "desc" : "asc",
    });
  }

  return (
    <section aria-label="Catálogo do Bosstiary" className="table-wrap bestiary-catalog boss-catalog">
      <BossPersonalFilters name={character?.name??"seu personagem"} selected={personalFilter} counts={counts} disabled={!character} onChange={value=>{setPersonalFilter(value);onPageChange(1);if(value!=='all')onSortChange({key:'next_reward',direction:'asc'})}} onNextReward={()=>{onSortChange({key:'next_reward',direction:'asc'});onPageChange(1)}}/>
      {questAccess.loading&&<CreatureLoading compact label="Conferindo acessos do personagem…"/>}
      {questAccess.error&&<p className="form-error">Checklist indisponível. Acessos permanecem não confirmados. <button type="button" className="small-button" onClick={questAccess.refresh}>Tentar novamente</button></p>}
      <div className="table-meta">
        <div className="bestiary-display-controls"><span>{formatNumber(totalRows)} bosses encontrados</span>
        <div className="bestiary-layout-toggle" role="group" aria-label="Visualização do Bosstiary"><button type="button" className={layout === "icons" ? "active" : ""} aria-pressed={layout === "icons"} onClick={() => changeLayout("icons")}><LayoutGrid size={16}/> Ícones</button><button type="button" className={layout === "list" ? "active" : ""} aria-pressed={layout === "list"} onClick={() => changeLayout("list")}><List size={16}/> Lista</button></div></div>
        <div className="pager-controls">
          <label>
            Exibir
            <select aria-label="Bosses por página" value={pageSize} onChange={(event) => onPageSizeChange(Number(event.target.value))}>
              <option value={10}>10</option>
              <option value={25}>25</option>
              <option value={50}>50</option>
              <option value={100}>100</option>
            </select>
          </label>
          <button type="button" className="small-button" disabled={currentPage <= 1} onClick={() => onPageChange(currentPage - 1)}>
            Anterior
          </button>
          <span>
            {currentPage} / {totalPages}
          </span>
          <button
            type="button"
            className="small-button"
            disabled={currentPage >= totalPages}
            onClick={() => onPageChange(currentPage + 1)}
          >
            Próxima
          </button>
        </div>
      </div>
      {layout === "icons" ? <div className="bestiary-icon-grid" role="list" aria-label="Bosses em ícones">{pageRows.map(item => <article role="listitem" key={item.boss_id} className={`bestiary-icon-card ${item.completed ? "complete" : item.kills > 0 ? "in-progress" : "not-started"}`}>
        <div className="bestiary-icon-tools"><button type="button" className={`objective-star ${favoriteIds.has(item.boss_id) ? "saved" : ""}`} disabled={favoriteDisabled} aria-pressed={favoriteIds.has(item.boss_id)} aria-label={`${favoriteIds.has(item.boss_id) ? "Remover" : "Adicionar"} ${item.name} ${favoriteIds.has(item.boss_id) ? "dos" : "aos"} objetivos de bosses`} onClick={() => onFavorite(item)}><Star size={17} fill={favoriteIds.has(item.boss_id) ? "currentColor" : "none"}/></button></div><button type="button" className="bestiary-icon-main" onClick={() => onDetails(item)} aria-label={`Ver informações de ${item.name}`}><span className="bestiary-icon-sprite"><BossAvatar item={item}/></span><strong className="bestiary-icon-name">{item.name}</strong><span className={`class-badge ${bossCategoryTone(item.category)}`}>{item.category}</span>{(item.required_level!=null||item.recommended_level!=null)&&<small className="boss-level-inline" title={item.level_note??'Consulte os requisitos no detalhe do boss.'}>{item.required_level!=null&&<span>Mín. {item.required_level}</span>}{item.recommended_level!=null&&<span>Rec. {item.recommended_level}+</span>}</small>}<span className="bestiary-icon-progress"><ProgressBar value={item.progress_percent} stages={bossStagesFor(item)}/></span><span className="bestiary-icon-kills">{formatNumber(item.kills)} / {formatNumber(item.kills_required)}</span><BossReadinessBadge assessment={assessment(item)}/><span className="bestiary-icon-stage">{item.completed ? "Completo" : `Próxima recompensa: ${formatNumber(nextBossStage(item)?.remaining??0)} kills · +${nextBossStage(item)?.points??0} BP`}</span></button>
        <div className="bestiary-icon-footer"><span><Trophy size={13}/> {item.boss_points_earned}/{item.boss_points_total} BP</span><button type="button" onClick={() => onManualUpdate(item)} aria-label={`Atualizar ${item.name}`} title="Editar progresso"><Pencil size={16}/><span>Editar</span></button></div>
      </article>)}</div> : <><div className="boss-compact-list" role="list" aria-label="Lista compacta de bosses">{pageRows.map(item=><article role="listitem" key={item.boss_id} className="boss-compact-card"><button type="button" id={`boss-list-${item.boss_id}`} className="boss-name-button boss-compact-open" aria-label={`Ver informações de ${item.name}`} onClick={()=>onDetails(item)}><BossAvatar item={item}/><span className="boss-compact-copy"><strong>{item.name}</strong><span className="boss-compact-level">{item.required_level==null?'Mín. a conferir':item.required_level===0?'Sem mínimo':`Mín. ${item.required_level}`}{item.recommended_level!=null&&` · Rec. ${item.recommended_level}+`}</span><ProgressBar value={item.progress_percent} stages={bossStagesFor(item)}/><span className="boss-compact-progress">{formatNumber(item.kills)} / {formatNumber(item.kills_required)} · {item.completed?'Completo':`+${nextBossStage(item)?.points??0} BP em ${formatNumber(nextBossStage(item)?.remaining??0)} kills`}</span><BossReadinessBadge assessment={assessment(item)}/></span><ChevronRight size={16}/></button></article>)}</div><table className="boss-desktop-table">
        <thead>
          <tr>
            <SortableTh label="Boss" sortKey="name" sortState={sortState} onSort={toggleSort} />
            <SortableTh label="Status" sortKey="status" sortState={sortState} onSort={toggleSort} />
            <SortableTh label="Progresso" sortKey="progress" sortState={sortState} onSort={toggleSort} />
            <SortableTh label="Restante" sortKey="remaining" sortState={sortState} onSort={toggleSort} />
            <SortableTh label="Boss Points" sortKey="charm" sortState={sortState} onSort={toggleSort} />
            <th></th>
          </tr>
        </thead>
        <tbody>
          {pageRows.map((item) => (
            <tr key={item.boss_id} className={item.completed?"catalog-row-complete":item.kills>0?"catalog-row-progress":"catalog-row-pending"}>
              <td>
                <div className="creature-name"><button type="button" className={`objective-star ${favoriteIds.has(item.boss_id) ? "saved" : ""}`} disabled={favoriteDisabled} aria-pressed={favoriteIds.has(item.boss_id)} aria-label={`${favoriteIds.has(item.boss_id) ? "Remover" : "Adicionar"} ${item.name} ${favoriteIds.has(item.boss_id) ? "dos" : "aos"} objetivos de bosses`} onClick={() => onFavorite(item)}><Star size={17} fill={favoriteIds.has(item.boss_id) ? "currentColor" : "none"}/></button>
                  <BossAvatar item={item} />
                  <div>
                    <button type="button" className="boss-name-button" onClick={() => onDetails(item)} title="Ver informações do boss"><strong>{item.name}</strong></button>
                    <span className={`class-badge ${bossCategoryTone(item.category)}`}>{item.category}</span>{(item.required_level!=null||item.recommended_level!=null)&&<small className="boss-level-inline" title={item.level_note??'Consulte os requisitos no detalhe do boss.'}>{item.required_level!=null&&<span>Mín. {item.required_level}</span>}{item.recommended_level!=null&&<span>Rec. {item.recommended_level}+</span>}</small>}
                  </div>
                </div>
              </td>
              <td>
                <span className={`status-pill ${item.completed ? "complete" : item.kills > 0 ? "progress" : ""}`}>
                  {item.completed ? "Completo" : item.kills > 0 ? "Em andamento" : "Não iniciado"}
                </span><BossReadinessBadge assessment={assessment(item)}/>
              </td>
              <td>
                <div className="progress-cell">
                  <ProgressBar value={item.progress_percent} stages={bossStagesFor(item)} />
                  <span>
                    {formatNumber(item.kills)} / {formatNumber(item.kills_required)}
                  </span>
                  <span className="stage-summary">
                    Estágio {item.current_stage}/3{item.completed?" · completo":""}
                  </span>{nextBossStage(item)&&<small>Próxima recompensa: {formatNumber(nextBossStage(item)!.remaining)} kills · +{nextBossStage(item)!.points} BP</small>}
                </div>
              </td>
              <td className="catalog-number-cell">{formatNumber(item.remaining_kills)}</td>
              <td className="catalog-number-cell">
                <div className="charm-cell">
                  <strong>{formatNumber(item.boss_points_earned)}</strong>
                  <span>/{formatNumber(item.boss_points_total)}</span>
                </div>
              </td>
              <td>
                <button type="button" className="bestiary-edit-button secondary" aria-label={`Atualizar ${item.name}`} title="Editar progresso" onClick={() => onManualUpdate(item)}><Pencil size={17}/></button>
              </td>
            </tr>
          ))}
        </tbody>
      </table></>}

      {totalRows === 0 && (
        <p className="empty table-empty">Nenhum boss corresponde aos filtros. Tente “Todos” ou revise os filtros de busca.</p>
      )}
    </section>
  );
}

function SortableTh({
  label,
  sortKey,
  sortState,
  onSort,
}: {
  label: string;
  sortKey: SortKey;
  sortState: SortState;
  onSort: (key: SortKey) => void;
}) {
  const active = sortState.key === sortKey;
  return (
    <th>
      <button type="button" className={`sort-header ${active ? "active" : ""}`} onClick={() => onSort(sortKey)}>
        {label}
        {active ? sortState.direction === "asc" ? <ArrowUp size={14} /> : <ArrowDown size={14} /> : <ArrowUpDown size={14} />}
      </button>
    </th>
  );
}

function CreatureAvatar({
  item,
  name,
  size = "md",
}: {
  item?: Pick<Creature, "name" | "image_url" | "bestiary_class">;
  name?: string;
  size?: "sm" | "md";
}) {
  const className = item?.bestiary_class ?? "";
  const [imageFailed, setImageFailed] = useState(false);
  useEffect(() => setImageFailed(false), [item?.image_url]);
  return (
    <div className={`creature-avatar ${size} ${classTone(className)}`}>
      {item?.image_url && !imageFailed ? <img src={item.image_url} alt="" loading="lazy" onError={() => setImageFailed(true)} /> : <ClassIcon value={className} size={size === "sm" ? 18 : 24} />}
    </div>
  );
}

function BossAvatar({ item, size = "md" }: { item: Pick<BosstiaryItem, "name" | "image_url" | "category">; size?: "sm" | "md" }) {
  const [failed, setFailed] = useState(false);
  useEffect(() => setFailed(false), [item.image_url]);
  return (
    <div className={`creature-avatar ${size} ${bossCategoryTone(item.category)}`}>
      {item.image_url && !failed ? <img src={item.image_url} alt="" loading="lazy" onError={() => setFailed(true)} /> : <Trophy size={size === "sm" ? 18 : 24} />}
    </div>
  );
}

function ClassIcon({ value, size }: { value?: string | null; size: number }) {
  const key = (value ?? "").toLowerCase();
  if (key === "dragon") return <Flame size={size} />;
  if (key === "demon") return <Skull size={size} />;
  if (key === "undead") return <Ghost size={size} />;
  if (key === "aquatic") return <Fish size={size} />;
  if (key === "amphibic") return <Droplets size={size} />;
  if (key === "bird") return <Bird size={size} />;
  if (key === "construct") return <ShieldCheck size={size} />;
  if (key === "elemental") return <Sparkles size={size} />;
  if (key === "extra dimensional") return <Sparkles size={size} />;
  if (key === "fey") return <Sparkles size={size} />;
  if (key === "giant") return <Mountain size={size} />;
  if (key === "human") return <User size={size} />;
  if (key === "humanoid") return <Users size={size} />;
  if (key === "lycanthrope") return <PawPrint size={size} />;
  if (key === "magical") return <Sparkles size={size} />;
  if (key === "mammal") return <PawPrint size={size} />;
  if (key === "plant") return <Leaf size={size} />;
  if (key === "reptile") return <Waves size={size} />;
  if (key === "slime") return <Droplets size={size} />;
  if (key === "vermin") return <Bug size={size} />;
  return <CircleHelp size={size} />;
}

function ClassBadge({ value }: { value?: string | null }) {
  return <span className={`class-badge ${classTone(value ?? "")}`}>{value || "Sem classe"}</span>;
}

function DifficultyBadge({ value }: { value?: string | null }) {
  return <span className={`difficulty-badge ${difficultyTone(value ?? "")}`}>{value || "Sem dificuldade"}</span>;
}

function classTone(value: string): string {
  const key = value.toLowerCase();
  if (["dragon", "demon", "undead"].includes(key)) return "tone-danger";
  if (["aquatic", "amphibic", "slime"].includes(key)) return "tone-water";
  if (["bird", "mammal", "reptile"].includes(key)) return "tone-nature";
  if (["construct", "extra dimensional", "magical", "elemental"].includes(key)) return "tone-arcane";
  if (["human", "humanoid", "giant"].includes(key)) return "tone-humanoid";
  return "tone-neutral";
}

function bossCategoryTone(value: string): string {
  const key = value.toLowerCase();
  if (key === "nemesis") return "tone-danger";
  if (key === "archfoe") return "tone-arcane";
  if (key === "bane") return "tone-humanoid";
  return "tone-neutral";
}

function difficultyTone(value: string): string {
  const key = value.toLowerCase();
  if (["harmless", "trivial"].includes(key)) return "diff-low";
  if (["easy"].includes(key)) return "diff-easy";
  if (["medium"].includes(key)) return "diff-medium";
  if (["hard", "challenging"].includes(key)) return "diff-hard";
  return "diff-neutral";
}

function stagesFor(item: Pick<BestiaryItem, "stage_1_kills" | "stage_2_kills" | "stage_3_kills" | "kills_required">): number[] {
  return [item.stage_1_kills ?? 0, item.stage_2_kills ?? 0, item.stage_3_kills || item.kills_required].filter(
    (value) => value > 0,
  );
}

function StageSummary({ item }: { item: BestiaryItem }) {
  const stages = stagesFor(item);
  if (stages.length === 0) return null;

  const currentStage = stages.filter((stage) => item.kills >= stage).length;
  const nextStage = stages.find((stage) => item.kills < stage);

  return (
    <span className="stage-summary">
      Estágio {currentStage}/{stages.length}
      {nextStage ? ` · próximo em ${formatNumber(Math.max(nextStage - item.kills, 0))}` : " · completo"}
    </span>
  );
}

function ProgressBar({ value, stages = [] }: { value: number; stages?: number[] }) {
  const finalStage = stages[stages.length - 1] || 0;
  return (
    <div className="progress-bar" aria-label={`${value}%`}>
      <span style={{ width: `${Math.min(Math.max(value, 0), 100)}%` }} />
      {finalStage > 0 &&
        stages.slice(0, -1).map((stage) => (
          <i
            key={stage}
            className="stage-marker"
            style={{ left: `${Math.min(Math.max((stage / finalStage) * 100, 0), 100)}%` }}
          />
        ))}
    </div>
  );
}

function HuntPlannerDialog({
  onEquipmentSaved,
  characterProfile,
  characterId,
  item,
  onClose,
  favorite, favoriteDisabled, onFavorite,
}: {
  onEquipmentSaved:(value:Equipment)=>void;
  characterProfile?: Character|null;
  characterId: number | null;
  item: BestiaryItem;
  onClose: () => void;
  favorite: boolean; favoriteDisabled: boolean; onFavorite: () => void;
}) {
  const [detailTab, setDetailTab] = useState<"hunts" | "damage" | "drops">("hunts");
  useEffect(() => setDetailTab("hunts"), [item.creature_id]);
  const [planner, setPlanner] = useState<HuntPlannerResponse | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(true);

  useEffect(() => {
    setBusy(true);
    setError("");
    let stopped = false;
    setPlanner(null);
    const path = characterId ? `/characters/${characterId}/hunt-planner/${item.creature_id}` : `/creatures/${item.creature_id}/hunt-planner`;
    void api<HuntPlannerResponse>(path)
      .then(value => { if (!stopped) setPlanner(value); })
      .catch((err) => { if (!stopped) setError(err instanceof Error ? err.message : "Falha ao carregar sugestões"); })
      .finally(() => { if (!stopped) setBusy(false); });
    return () => { stopped = true; };
  }, [characterId, item.creature_id]);

  return (
    <Dialog title={`Planejador beta: ${item.name}`} onClose={onClose}>
      <div className="dialog-stack wide">
        <button type="button" className={`objective-save-button ${favorite ? "saved" : ""}`} aria-pressed={favorite} disabled={favoriteDisabled} onClick={onFavorite}
          title={!characterId ? "Selecione um personagem para salvar objetivos" : undefined}><Star size={17} fill={favorite ? "currentColor" : "none"} />{favorite ? "Salvo nos seus objetivos" : "Adicionar aos objetivos"}</button>
        <p className="beta-note">
          Sugestões experimentais baseadas em base curada. O histórico das suas hunts não é usado neste cálculo.
        </p>
        {!characterId && <p className="online-note">Exibindo sugestões gerais, sem considerar o progresso de um personagem.</p>}
        <div className="planner-creature-summary"><CreatureAvatar item={item} /><div><strong>{item.name}</strong><p>{formatNumber(item.kills)} / {formatNumber(item.kills_required)} kills · {item.charm_points} Charm Points</p><ProgressBar value={item.progress_percent} stages={stagesFor(item)} /></div></div>
        {planner?.suggestions.some(spot=>spot.map_point)&&<button type="button" className="secondary" onClick={()=>openWorldMap({creatureName:item.name})}><MapPin size={15}/> Buscar esta criatura no mapa</button>}
        {characterProfile&&<CharacterSkillSummary vocation={characterProfile.vocation} skills={characterProfile.skills} planning/>}<nav className="online-segments creature-detail-tabs" aria-label="Detalhes da criatura"><button type="button" aria-pressed={detailTab === "hunts"} onClick={() => setDetailTab("hunts")}><MapPin size={15}/> Hunts sugeridas</button><button type="button" aria-pressed={detailTab === "damage"} onClick={() => setDetailTab("damage")}><ShieldCheck size={15}/> Danos recebidos</button><button type="button" aria-pressed={detailTab === "drops"} onClick={()=>setDetailTab("drops")}><Archive size={15}/> Drops relevantes</button></nav>
        {detailTab === "drops" && <CreatureDrops creatureId={item.creature_id} load={loadCreatureDrops} base={API_BASE}/>}
        {detailTab === "damage" && <CreatureCombatDetails creatureId={item.creature_id} load={loadCreatureCombat}/>}
        {detailTab === "hunts" && <>
        {busy && <CreatureLoading label="Carregando sugestões..." />}
        {error && <p className="form-error">{error}</p>}
        {!busy && planner && planner.suggestions.length === 0 && (
          <p className="empty dark">Ainda não há huntspot cadastrado para esta criatura na base beta.</p>
        )}
        {planner && planner.suggestions.length > 0 && (
          <div className="planner-list">
            {planner.suggestions.map((spot) => (
              <article className="planner-card" key={spot.slug}>
                <div className="planner-card-head">
                  <div>
                    <p className="eyebrow">Sugestão beta</p>
                    <h3>{spot.name}</h3>
                  </div>
                  <span className={`confidence-pill ${spot.confidence}`}>confiança {spot.confidence}</span>
                </div>

                <div className="planner-meta">
                  <span>
                    <MapPin size={14} />
                    {spot.location}
                  </span>
                  <span>Level {spot.recommended_level}</span>
                  <span>{spot.useful_creatures_count} criaturas úteis</span>
                  <span>{formatNumber(spot.useful_charm_points)} CP potenciais</span>
                </div>

                <MapSpotButton slug={spot.slug} mapped={spot.map_point}/><QuestAccessBadge spotSlug={spot.slug}/><p className="planner-notes">{spot.access_notes}</p>

                {characterProfile && <HuntEquipmentAdvice key={`${characterId}-${spot.slug}-${characterProfile.level}-${characterProfile.vocation}-${characterProfile.world}`} characterId={characterProfile.id} spotSlug={spot.slug} equipment={characterProfile.equipment??{}} request={api} onEquipmentSaved={onEquipmentSaved}/>}
                <div className="planner-creatures">
                  {spot.creatures.map((creature) => (
                    <div className={`planner-creature ${creature.useful ? "useful" : ""}`} key={creature.creature_id}>
                      <CreatureAvatar item={creature} size="sm" />
                      <div>
                        <strong>
                          {creature.name}
                          {creature.is_target ? " · alvo" : ""}
                        </strong>
                        <span>
                          {creature.completed
                            ? "completo"
                            : `faltam ${formatNumber(creature.remaining_kills)} de ${formatNumber(creature.kills_required)}`}
                        </span>
                      </div>
                      <span className={`density-pill density-${creature.density}`}>{creature.density}</span>
                    </div>
                  ))}
                </div>

                <div className="planner-tags">
                  {spot.tags.map((tag) => (
                    <span key={tag}>{tag}</span>
                  ))}
                  <span>{spot.source}</span>
                </div>
              </article>
            ))}
          </div>
        )}
        </>}
      </div>
    </Dialog>
  );
}

function ManualDialog({
  characterId,
  item,
  onClose,
  onSaved,
}: {
  characterId: number;
  item: BestiaryItem;
  onClose: () => void;
  onSaved: () => Promise<void>;
}) {
  const [kills, setKills] = useState(String(item.kills));
  const [echoWardenCompleted, setEchoWardenCompleted] = useState(Boolean(item.echo_warden_completed));
  const [animusMastery, setAnimusMastery] = useState(Boolean(item.animus_mastery));
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const validKills = kills.trim() !== "" && Number.isSafeInteger(Number(kills)) && Number(kills) >= 0 && Number(kills) <= 2147483647;
  async function save() {
    if (!validKills) { setError("Informe uma quantidade inteira entre 0 e 2.147.483.647."); return; }
    setSaving(true);
    setError("");
    try {
      await api(`/characters/${characterId}/bestiary/${item.creature_id}`, {
        method: "PATCH",
        body: JSON.stringify({ kills: Number(kills), echo_warden_completed: echoWardenCompleted, animus_mastery: animusMastery }),
      });
      await onSaved();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao salvar");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Dialog title="Atualizar Bestiary" onClose={onClose}>
      <div className="dialog-stack">
        <div className="target-summary bestiary-edit-summary"><CreatureAvatar item={item}/>
          <strong>{item.name}</strong>
          <span>
            atual: {formatNumber(item.kills)} · meta: {formatNumber(item.kills_required)}
          </span>
        </div>
        <label className="field-label" htmlFor="manual-kills">
          Kills atuais
        </label>
        <input
          id="manual-kills"
          type="number"
          min="0"
          max="2147483647"
          step="1"
          value={kills}
          onChange={(event) => setKills(event.target.value)}
        />
        <ProgressBar value={validKills ? Math.min(100, Number(kills)/item.kills_required*100) : item.progress_percent}/>
        <div className="bestiary-edit-flags"><label className={`checkbox-row ${echoWardenCompleted ? "selected" : ""}`}>
          <input
            type="checkbox"
            checked={echoWardenCompleted}
            onChange={(event) => setEchoWardenCompleted(event.target.checked)}
          />
          <Ghost size={19}/> Echo Warden concluído (+{item.echo_warden_charm_points ?? echoWardenPoints(item)} Charm Points)
        </label>
        <label className={`checkbox-row ${animusMastery ? "selected" : ""}`}><input type="checkbox" checked={animusMastery} onChange={event => setAnimusMastery(event.target.checked)}/><Gem size={17}/> Animus Mastery conquistado</label></div>
        <p className="animus-help">Marque após desbloquear no jogo. O bônus de XP vale para esta criatura, independentemente dos kills. Não concede Charm Points.</p>
        {error && <p className="form-error">{error}</p>}
        <button type="button" onClick={save} disabled={saving || !validKills}>
          {saving ? "Salvando" : "Salvar progresso"}
        </button>
      </div>
    </Dialog>
  );
}

function BossManualDialog({
  characterId,
  item,
  onClose,
  onSaved,
}: {
  characterId: number;
  item: BosstiaryItem;
  onClose: () => void;
  onSaved: () => Promise<void>;
}) {
  const [kills, setKills] = useState(String(item.kills));
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function save() {
    setSaving(true);
    setError("");
    try {
      await api(`/characters/${characterId}/bosstiary/${item.boss_id}`, {
        method: "PATCH",
        body: JSON.stringify({ kills: Number(kills) }),
      });
      await onSaved();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao salvar");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Dialog title="Atualizar boss" onClose={onClose}>
      <div className="dialog-stack">
        <div className="target-summary">
          <strong>{item.name}</strong>
          <span>
            {item.category} · atual: {formatNumber(item.kills)} · meta: {formatNumber(item.kills_required)}
          </span>
          <span>
            estágios: {item.stage_1_kills}/{item.stage_2_kills}/{item.stage_3_kills} · pontos: {item.stage_1_points}/
            {item.stage_2_points}/{item.stage_3_points}
          </span>
        </div>
        <label className="field-label" htmlFor="boss-manual-kills">
          Kills atuais
        </label>
        <input
          id="boss-manual-kills"
          type="number"
          min="0"
          value={kills}
          onChange={(event) => setKills(event.target.value)}
        />
        {error && <p className="form-error">{error}</p>}
        <button type="button" onClick={save} disabled={saving}>
          {saving ? "Salvando" : "Salvar valor absoluto"}
        </button>
      </div>
    </Dialog>
  );
}

function PawFurDialog({
  characterId,
  creatures,
  onClose,
}: {
  characterId: number;
  creatures: Creature[];
  onClose: () => void;
}) {
  const [overview, setOverview] = useState<PawFurOverview | null>(null);
  const [editValues, setEditValues] = useState<Record<string, { kills: string; completed_runs: string; boss_killed: boolean; active: boolean }>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const creatureByName = useMemo(() => {
    return new Map(creatures.map((creature) => [normalizeCreatureName(creature.name), creature]));
  }, [creatures]);

  function valuesFromOverview(payload: PawFurOverview) {
    return Object.fromEntries(
      payload.tasks.map((task) => [
        task.slug,
        {
          kills: String(task.kills),
          completed_runs: String(task.completed_runs),
          boss_killed: task.boss_killed,
          active: task.active,
        },
      ]),
    );
  }

  async function loadOverview() {
    setBusy(true);
    setError("");
    try {
      const payload = await api<PawFurOverview>(`/characters/${characterId}/paw-and-fur`);
      setOverview(payload);
      setEditValues(valuesFromOverview(payload));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao carregar Paw and Fur");
    } finally {
      setBusy(false);
    }
  }

  async function saveTask(task: PawFurTask) {
    const values = editValues[task.slug];
    if (!values) return;
    const kills = Number(values.kills);
    const completedRuns = Number(values.completed_runs);
    if (!Number.isInteger(kills) || kills < 0 || !Number.isInteger(completedRuns) || completedRuns < 0) {
      setError("Informe apenas números inteiros positivos");
      return;
    }

    setBusy(true);
    setError("");
    try {
      const payload = await api<PawFurOverview>(`/characters/${characterId}/paw-and-fur/tasks/${task.slug}`, {
        method: "PATCH",
        body: JSON.stringify({
          kills,
          completed_runs: completedRuns,
          boss_killed: values.boss_killed,
          active: values.active,
        }),
      });
      setOverview(payload);
      setEditValues(valuesFromOverview(payload));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao salvar task");
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    void loadOverview();
  }, [characterId]);

  return (
    <Dialog title="Paw and Fur" onClose={onClose}>
      <div className="dialog-stack wide">
        {error && <p className="form-error">{error}</p>}
        {busy && <CreatureLoading label="Carregando..." />}
        {overview && (
          <>
            <div className="hunt-summary-grid detail-grid">
              <span>{formatNumber(overview.summary.task_points)} Task Points</span>
              <span>Rank {overview.summary.current_rank.name}</span>
              <span>{overview.summary.eligible_tasks} tasks elegíveis</span>
              <span>{overview.summary.active_tasks} ativas</span>
              <span>{overview.summary.bosses_killed} bosses mortos</span>
            </div>
            <p className="beta-note">
              Fonte: {overview.source.name}. {overview.summary.boss_points_note}
            </p>
            <div className="paw-task-list">
              {[...overview.tasks].sort((a, b) => Number(b.active) - Number(a.active)).map((task) => {
                const values = editValues[task.slug] ?? {
                  kills: String(task.kills),
                  completed_runs: String(task.completed_runs),
                  boss_killed: task.boss_killed,
                  active: task.active,
                };
                const changed =
                  values.kills !== String(task.kills) ||
                  values.completed_runs !== String(task.completed_runs) ||
                  values.boss_killed !== task.boss_killed ||
                  values.active !== task.active;

                return (
                  <article className={`paw-task-card ${task.eligible ? "eligible" : ""} ${task.active ? "active" : ""}`} key={task.slug}>
                    <div>
                      <strong>{task.name}</strong>
                      <span>
                        Level {task.level_range} · {formatNumber(task.amount)} kills · {task.task_points} points
                      </span>
                      <div className="paw-creature-sprites">
                        {task.creatures.map((creatureName) => {
                          const creature = creatureByName.get(normalizeCreatureName(creatureName));
                          return (
                            <span className="paw-creature-chip" key={creatureName}>
                              <CreatureAvatar item={creature} name={creatureName} size="sm" />
                              {creatureName}
                            </span>
                          );
                        })}
                      </div>
                      {task.boss && (
                        <span>
                          Boss: {task.boss}
                          {task.location ? ` · ${task.location}` : ""}
                        </span>
                      )}
                    </div>
                    <div className="progress-cell">
                      <div className="progress-bar">
                        <span style={{ width: `${Math.min(task.progress_percent, 100)}%` }} />
                      </div>
                      <span className="stage-summary">
                        {formatNumber(task.kills)} / {formatNumber(task.amount)} · faltam {formatNumber(task.remaining_kills)}
                      </span>
                    </div>
                    <div className="paw-task-controls">
                      <label className="checkbox-row compact-checkbox">
                        <input
                          type="checkbox"
                          checked={values.active}
                          onChange={(event) =>
                            setEditValues((current) => ({
                              ...current,
                              [task.slug]: { ...values, active: event.target.checked },
                            }))
                          }
                        />
                        Ativa
                      </label>
                      <label className="hunt-kill-input">
                        <span>Kills</span>
                        <input
                          type="number"
                          min="0"
                          step="1"
                          value={values.kills}
                          onChange={(event) =>
                            setEditValues((current) => ({
                              ...current,
                              [task.slug]: { ...values, kills: event.target.value },
                            }))
                          }
                        />
                      </label>
                      <label className="hunt-kill-input">
                        <span>Completas</span>
                        <input
                          type="number"
                          min="0"
                          max={task.repeat_limit ?? undefined}
                          step="1"
                          value={values.completed_runs}
                          onChange={(event) =>
                            setEditValues((current) => ({
                              ...current,
                              [task.slug]: { ...values, completed_runs: event.target.value },
                            }))
                          }
                        />
                      </label>
                      {task.boss && (
                        <label className="checkbox-row compact-checkbox">
                          <input
                            type="checkbox"
                            checked={values.boss_killed}
                            onChange={(event) =>
                              setEditValues((current) => ({
                                ...current,
                                [task.slug]: { ...values, boss_killed: event.target.checked },
                              }))
                            }
                          />
                          Boss
                        </label>
                      )}
                      <button type="button" className="small-button" disabled={busy || !changed} onClick={() => void saveTask(task)}>
                        Salvar
                      </button>
                    </div>
                  </article>
                );
              })}
            </div>
          </>
        )}
      </div>
    </Dialog>
  );
}

type BazaarComparison = {
  name: string; url: string; notice: string; unmapped: number; mine: number; theirs: number;
  rows: Array<{ name: string; class: string; mine: number; theirs: number; required: number; difference: number;
    image_url?: string; my_echo: boolean; their_echo: boolean | null; my_mastery?: boolean; their_mastery: boolean | null }>;
};
type BazaarImportRequired = { status: "requires_html"; url: string; notice: string };

function BazaarDialog({ characterId, onClose }: { characterId: number; onClose: () => void }) {
  const [url, setUrl] = useState("");
  const [html, setHtml] = useState("");
  const [data, setData] = useState<BazaarComparison | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [filter, setFilter] = useState("all");
  const [importNotice, setImportNotice] = useState("");
  const [fileName, setFileName] = useState("");
  const auctionLink = (() => {
    try {
      const parsed = new URL(url);
      return parsed.protocol === "https:" && ["tibia.com", "www.tibia.com"].includes(parsed.hostname)
        && /^\d+$/.test(parsed.searchParams.get("auctionid") ?? "") ? parsed.href : "";
    } catch { return ""; }
  })();
  async function compare() {
    setBusy(true); setError(""); setData(null); setImportNotice("");
    try {
      const result = await api<BazaarComparison | BazaarImportRequired>(`/characters/${characterId}/bazaar/compare`, {
        method: "POST", body: JSON.stringify({ url, html }),
      });
      if ("status" in result && result.status === "requires_html") setImportNotice(result.notice);
      else if ("rows" in result && Array.isArray(result.rows)) setData(result);
      else throw new Error("O servidor retornou uma comparação incompleta. Atualize a página e tente novamente.");
    } catch (err) {
      if (err instanceof ApiError && err.status === 424) setImportNotice(err.message);
      else setError(err instanceof Error ? err.message : "Falha ao comparar");
    }
    finally { setBusy(false); }
  }
  const rows = (Array.isArray(data?.rows) ? data.rows : []).filter(row => filter === "all" || (filter === "behind" && row.difference < 0)
    || (filter === "ahead" && row.difference > 0) || (filter === "equal" && row.difference === 0)) ?? [];
  return <Dialog title="Comparar Bazar (beta)" onClose={onClose}>
    <div className="dialog-stack wide">
      <label className="field-label">Link do leilão</label>
      <input type="url" value={url} disabled={busy} onChange={event => { setUrl(event.target.value); setData(null); setHtml(""); setFileName(""); setImportNotice(""); setError(""); }} placeholder="https://www.tibia.com/charactertrade/?..." />
      {importNotice && <section className="empty-state" role="status">
        <h3>Continue com a página salva</h3>
        <p>{importNotice}</p>
        {auctionLink && <a href={auctionLink} target="_blank" rel="noopener noreferrer">Abrir leilão no Tibia.com ↗</a>}
        <ol>
          <li>Abra o leilão e conclua a verificação do site, se aparecer.</li>
          <li>Confira se a seção Bestiary Progress está presente.</li>
          <li>Use Salvar página como… no navegador (Ctrl+S no Windows ou ⌘S no Mac) e escolha HTML.</li>
          <li>Importe o arquivo abaixo e clique em Comparar página importada.</li>
        </ol>
      </section>}
      <label className="file-picker"><FolderOpen size={16} /> Importar HTML do leilão
        <input type="file" disabled={busy} accept=".html,.htm,text/html" onChange={async event => {
          const file = event.target.files?.[0];
          if (!file) return;
          setError(""); setData(null); setHtml(""); setFileName("");
          if (file.size > 8_000_000) { setError("O arquivo deve ter até 8 MB."); event.target.value = ""; return; }
          try { setHtml(await file.text()); setFileName(file.name); }
          catch { setError("Não foi possível ler o arquivo. Tente salvar a página novamente."); }
          event.target.value = "";
        }} />
      </label>
      {html && <p role="status">Página carregada: {fileName}</p>}
      <button type="button" disabled={busy || !url.trim()} onClick={() => void compare()}>{busy ? "Comparando…" : html ? "Comparar página importada" : "Comparar"}</button>
      {error && <p className="form-error">{error}</p>}
      {data && Array.isArray(data.rows) && <>
        <h3>{data.name}</h3>
        <div className="bazaar-overview">
          <div className="bazaar-stat ahead"><ArrowUp size={18} /><strong>{data.rows.filter(r => r.difference > 0).length}</strong><span>À frente</span></div>
          <div className="bazaar-stat behind"><ArrowDown size={18} /><strong>{data.rows.filter(r => r.difference < 0).length}</strong><span>Atrás</span></div>
          <div className="bazaar-stat equal"><Check size={18} /><strong>{data.rows.filter(r => r.difference === 0).length}</strong><span>Empatadas</span></div>
        </div>
        <div className="bazaar-distribution" aria-label="Distribuição das diferenças">
          {(["ahead", "behind", "equal"] as const).map(kind => <div key={kind} className={kind} style={{ width: `${data.rows.length ? 100 * data.rows.filter(r => kind === "ahead" ? r.difference > 0 : kind === "behind" ? r.difference < 0 : r.difference === 0).length / data.rows.length : 0}%` }} />)}
        </div>
        <table className="bazaar-totals"><thead><tr><th>Indicador</th><th>Meu personagem</th><th>{data.name}</th></tr></thead><tbody>
          <tr><td>Completos</td><td>{data.rows.filter(r => r.mine >= r.required).length}</td><td>{data.rows.filter(r => r.theirs >= r.required).length}</td></tr>
          <tr><td>Echo Wardens</td><td>{data.rows.filter(r => r.my_echo).length}</td><td>{data.rows.some(r => r.their_echo !== null) ? data.rows.filter(r => r.their_echo).length : "Não informado"}</td></tr>
          <tr><td>Animus Mastery</td><td>{data.rows.filter(r => r.my_mastery).length}</td><td>{data.rows.some(r => r.their_mastery !== null) ? data.rows.filter(r => r.their_mastery).length : "Não informado"}</td></tr>
        </tbody></table>
        <div className="hunt-summary-grid"><span>Suas kills válidas: {formatNumber(data.mine)}</span><span>Bazar: {formatNumber(data.theirs)}</span></div>
        <p>{data.notice}</p>
        {data.unmapped > 0 && <p>{data.unmapped} criaturas sem correspondência no catálogo.</p>}
        <select value={filter} onChange={event => setFilter(event.target.value)}>
          <option value="all">Todas</option><option value="behind">Estou atrás</option><option value="ahead">Estou à frente</option><option value="equal">Mesmo progresso</option>
        </select>
        <div style={{ overflowX: "auto", maxHeight: 420 }}><table>
          <thead><tr><th>Criatura</th><th>Meu personagem</th><th>Bazar</th><th>Diferença</th><th>Echo: meu / Bazar</th><th>Mastery Bazar</th></tr></thead>
          <tbody>{rows.map(row => <tr key={row.name} className={`bazaar-row ${row.difference > 0 ? "ahead" : row.difference < 0 ? "behind" : "equal"}`}>
            <td><strong>{row.name}</strong><br /><small>{row.class}</small></td>
            <td>{formatNumber(row.mine)} / {formatNumber(row.required)}<progress max={row.required || 1} value={row.mine} /></td>
            <td>{formatNumber(row.theirs)} / {formatNumber(row.required)}<progress max={row.required || 1} value={row.theirs} /></td>
            <td><strong>{row.difference > 0 ? "+" : ""}{formatNumber(row.difference)}</strong><br /><small>{row.difference > 0 ? "À frente" : row.difference < 0 ? "Atrás" : "Empatado"}</small></td>
            <td>{row.my_echo ? "Sim" : "Não"} / {row.their_echo === null ? "—" : row.their_echo ? "Sim" : "Não"}</td>
            <td>{row.their_mastery === null ? "—" : row.their_mastery ? "Sim" : "Não"}</td>
          </tr>)}</tbody>
        </table></div>
      </>}
    </div>
  </Dialog>;
}

function HuntDialog({
  characterId,
  characters,
  onClose,
  onImported,
  onViewHistory,
  initialText,
}: {
  characterId: number;
  characters: Character[];
  onClose: () => void;
  onImported: (recipient: Character) => Promise<void>;
  onViewHistory:(recipient:Character)=>void;
  initialText?:string;
}) {
  const [recipientId, setRecipientId] = useState(characterId);
  const [text, setText] = useState(initialText??"");
  const recipient = characters.find(row => row.id === recipientId);
  if (!recipient) return <Dialog title="Importar hunt" onClose={onClose}><p role="alert" className="form-error">O personagem escolhido não está disponível. Feche e abra o registro da hunt novamente.</p></Dialog>;
  // Each recipient owns its preview and pending requests. Switching keeps the
  // report, but discards all character-specific adjustments, tasks and impact.
  return <HuntImportForm key={recipient.id} characterId={recipient.id} characterName={recipient.name}
    characters={characters} onRecipientChange={setRecipientId} text={text} setText={setText}
    onClose={onClose} onViewHistory={()=>onViewHistory(recipient)} onImported={() => onImported(recipient)} />;
}

function HuntImportForm({ characterId, characterName, characters, onRecipientChange, text, setText, onClose, onImported,onViewHistory }: {
  characterId: number;
  characterName: string;
  characters: Character[];
  onRecipientChange: (id: number) => void;
  text: string;
  setText: (value: string) => void;
  onClose: () => void;
  onImported: () => Promise<void>;
  onViewHistory:()=>void;
}) {
  const [preview, setPreview] = useState<{
    spot_suggestions?: SpotSuggestion[];
    duplicated: boolean;
    summary: HuntSummary;
    items: HuntPreviewItem[];
    loot_items: HuntLootItem[];
    paw_fur_matches: PawFurHuntMatch[];
    differential?: HuntDifferential | null;
  } | null>(null);
  const [previewTab,setPreviewTab]=useState<'creatures'|'loot'|'details'>('creatures');
  useEffect(()=>{if(!preview)return;const frame=requestAnimationFrame(()=>{document.querySelector('.hunt-import-dialog .dialog-content')?.scrollTo({top:0});document.getElementById('hunt-tab-creatures')?.focus({preventScroll:true})});return()=>cancelAnimationFrame(frame)},[!!preview]);
  const [spotSlug, setSpotSlug] = useState<string | null>(null);
  const [spotPromptVersion, setSpotPromptVersion] = useState(0);
  const [lootValues, setLootValues] = useState<Record<string,string>>({});
  const [previewEditValues, setPreviewEditValues] = useState<Record<string, string>>({});
  const [pawFurConfirm, setPawFurConfirm] = useState<Record<string, boolean>>({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [impact, setImpact] = useState<{ key: string; data: HuntImpactData } | null>(null);
  const [impactError, setImpactError] = useState("");
  const [impactRevision, setImpactRevision] = useState(0);
  const [applied, setApplied] = useState<HuntImpactData | null>(null);
  const [refreshNotice, setRefreshNotice] = useState("");
  const importInFlight = useRef(false);
  const pendingAdjustments = preview ? buildPreviewAdjustments(preview.items, previewEditValues) : null;
  const impactKey = preview && pendingAdjustments !== null ? JSON.stringify({ text, adjustments: pendingAdjustments }) : "";
  const impactReady = !!impact && impact.key === impactKey && !impact.data.duplicate;
  useEffect(() => {
    let stopped = false;
    // The initial projection arrives with the preview. Only edits need recalculation.
    if (impact?.key === impactKey) return;
    setImpact(null); setImpactError("");
    if (!impactKey || applied) return;
    const timer = window.setTimeout(() => {
      void api<HuntImpactData>(`/characters/${characterId}/hunt-analyser/impact`, { method: "POST", body: impactKey })
        .then(data => { if (!stopped) setImpact({ key: impactKey, data }); })
        .catch(err => { if (!stopped) setImpactError(err instanceof Error ? err.message : "Não foi possível calcular o impacto."); });
    }, 300);
    return () => { stopped = true; window.clearTimeout(timer); };
  }, [characterId, impactKey, impactRevision, applied]);
  const significantKills = preview
    ? significantKillsFromPreview(preview.items, previewEditValues)
    : 0;
  const editedTotalKills = preview?.items.reduce((sum, item) => {
    const value = Number(previewEditValues[huntItemKey(item)] ?? huntItemKills(item));
    return sum + (Number.isInteger(value) && value >= 0 ? value : 0);
  }, 0) ?? 0;
  const editedKillsPerHour = preview ? killsPerHour(editedTotalKills, preview.summary.duration_seconds) : null;

  async function buildPreview() {
    void loadHuntImpact().catch(() => {});
    setBusy(true);
    setError("");
    try {
      const payload = await api<{
        impact?: HuntImpactData;
        spot_suggestions?: SpotSuggestion[];
    duplicated: boolean;
        summary: HuntSummary;
        items: HuntPreviewItem[];
        loot_items: HuntLootItem[];
        paw_fur_matches: PawFurHuntMatch[];
        differential?: HuntDifferential | null;
      }>(
        `/characters/${characterId}/hunt-analyser/preview`,
        { method: "POST", body: JSON.stringify({ text }) },
      );
      setSpotSlug(null);
      setSpotPromptVersion(value => value + 1);
      setLootValues({});
      setPreviewTab('creatures');
      setPreview(payload);
      setPreviewEditValues(editValuesFromHuntItems(payload.items));
      setImpact(payload.impact ? { key: JSON.stringify({ text, adjustments: [] }), data: payload.impact } : null);
      setPawFurConfirm(
        Object.fromEntries(payload.paw_fur_matches.map((match) => [match.task_slug, match.applied_kills > 0])),
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao gerar prévia");
    } finally {
      setBusy(false);
    }
  }

  async function importHunt() {
    if (!preview || !impactReady || importInFlight.current || applied) return;
    const adjustments = buildPreviewAdjustments(preview.items, previewEditValues);
    if (adjustments === null) {
      setError("Informe apenas números inteiros positivos na prévia");
      return;
    }
    const loot_adjustments = lootEdits(preview.loot_items, lootValues);
    if (!loot_adjustments) { setError("Confira as quantidades dos itens antes de importar."); return; }
    const paw_fur_updates =
      preview.paw_fur_matches
        .filter((match) => pawFurConfirm[match.task_slug] && match.applied_kills > 0)
        .map((match) => ({ task_slug: match.task_slug, kills: match.applied_kills }));

    importInFlight.current = true;
    setBusy(true);
    setError("");
    try {
      const result = await api<{ impact: HuntImpactData }>(`/characters/${characterId}/hunt-analyser/import`, {
        method: "POST",
        body: JSON.stringify({ text, adjustments, paw_fur_updates, loot_adjustments, spot_slug: spotSlug }),
      });
      setApplied(result.impact);
      // The write is complete. Refresh the background without blocking the receipt.
      void onImported().catch(() => setRefreshNotice("A hunt foi registrada. Atualize o dashboard ao fechar para consultar o resumo mais recente."));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao importar");
    } finally {
      importInFlight.current = false;
      setBusy(false);
    }
  }

  async function loadFile(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      const content = await file.text();
      setText(content);
      setPreview(null);
      setPreviewEditValues({});
      setPawFurConfirm({});
    } catch {
      setError("Não foi possível ler o arquivo selecionado");
    } finally {
      setBusy(false);
    }
  }

  if (applied) return <Dialog title={`Hunt registrada · ${characterName}`} busy={busy} footer={<div className="dialog-actions"><button autoFocus disabled={busy} onClick={onClose}><Check size={17} /> Concluir</button><button className="secondary" disabled={busy} onClick={onViewHistory}><History size={16}/>Ver histórico</button><button className="secondary" disabled={busy} onClick={() => { setApplied(null); setText(""); setPreview(null); setPreviewTab('creatures'); setPreviewEditValues({}); setPawFurConfirm({}); setError(""); setRefreshNotice(""); }}>Outra hunt</button></div>} onClose={() => { if (!busy) onClose(); }}>
    <div className="dialog-stack wide"><React.Suspense fallback={<CreatureLoading label="Preparando o resultado…" />}><HuntImpactPanel key="confirmed" data={applied} confirmed /></React.Suspense>{refreshNotice && <p role="status" className="comparison-note">{refreshNotice}</p>}</div>
  </Dialog>;
  return (
    <Dialog initialFocus="#hunt-report" busy={busy} title={preview?'Conferir hunt':'Registrar hunt'} className="hunt-import-dialog" onClose={() => { if (!busy) onClose(); }} footer={<div className="dialog-actions">{preview?<><button type="button" className="secondary" disabled={busy} onClick={()=>{setPreview(null);setError('')}}>Voltar aos dados</button><button type="button" className="primary-action" onClick={importHunt} disabled={busy || !impactReady || !lootEdits(preview.loot_items, lootValues) || (preview.differential?.fully_imported || (preview.duplicated && !hasPreviewAdjustments(preview.items, previewEditValues)))}>{busy?'Registrando…':`Confirmar em ${characterName}`}</button></>:<><button type="button" className="secondary" disabled={busy} onClick={onClose}>Cancelar</button><button type="button" onClick={buildPreview} disabled={busy || !text.trim()}>{busy?'Preparando…':'Gerar prévia'}<ChevronRight size={16}/></button></>}</div>}>
      <div className="dialog-stack wide">
        <ol className="hunt-import-steps" aria-label="Etapas do registro"><li aria-current={!preview?'step':undefined}><span>{preview?<Check size={14}/>:1}</span>Dados da hunt</li><li aria-current={preview?'step':undefined}><span>2</span>Conferir e registrar</li></ol>
        <label className="hunt-recipient" htmlFor="hunt-recipient">
          <span><User size={18} aria-hidden="true" /> Atribuir hunt a</span>
          <select id="hunt-recipient" value={characterId} disabled={busy} onChange={event => onRecipientChange(Number(event.target.value))}>
            {characters.map(character => <option key={character.id} value={character.id}>{character.name}{character.world ? ` · ${character.world}` : ""}</option>)}
          </select>
          <small>{preview?"Trocar o personagem exige uma nova prévia.":"As kills e o loot serão atribuídos a este personagem."}</small>
        </label>
        {!preview&&<><label className="hunt-report-label" htmlFor="hunt-report">Cole o relatório do Hunt Analyser</label><textarea autoFocus id="hunt-report" value={text} disabled={busy} onChange={event=>{setText(event.target.value);setPreview(null);setPreviewEditValues({});setPawFurConfirm({})}} placeholder={"Session data: ...\nKilled Monsters:\n  10x dragon"}/><label className="file-picker hunt-file-alternative"><FolderOpen size={17}/> Ou escolher um arquivo JSON<input aria-label="Importar arquivo JSON do Hunt Analyser" type="file" accept=".json,application/json,text/plain" disabled={busy} onChange={loadFile}/></label></>}
        {preview && <HuntSpotSelector key={spotPromptVersion} autoOpen={false} characterId={characterId} request={api} value={spotSlug} onChange={setSpotSlug} suggestions={preview.spot_suggestions} disabled={busy} />}
        {busy && <CreatureLoading compact label="Processando a hunt…" />}
        {error && <p role="alert" className="form-error">{error}</p>}
        {preview&&!impactReady&&!busy&&<div className="hunt-review-status" aria-live="polite">{impactError?<p role="alert" className="form-error">{impactError}<button className="small-button" onClick={()=>setImpactRevision(value=>value+1)}>Recalcular impacto</button></p>:pendingAdjustments===null?<p role="status">Corrija as quantidades das criaturas para continuar.</p>:!preview.duplicated&&!preview.differential?.fully_imported?<CreatureLoading compact label="Calculando o progresso desta hunt…"/>:null}</div>}
        {preview?.duplicated && !hasPreviewAdjustments(preview.items, previewEditValues) && (
          <p className="form-error">Este Hunt Analyser já foi importado para este personagem.</p>
        )}
        {preview && (
          <>
            {preview.differential && (
              <p className="form-success">
                Hunt acumulada detectada. {preview.differential.previous_import_count ?? 1} {(preview.differential.previous_import_count ?? 1) === 1 ? "hunt já registrada foi descontada" : "hunts já registradas foram descontadas"} das kills e do loot. {preview.differential.fully_imported ? "Todo o período já foi importado." : "Será aplicada somente a diferença do período:"}{" "}
                {!preview.differential.fully_imported && (preview.differential.uncovered_periods ?? [preview.differential.applied_session_data]).join("; ")}.
              </p>
            )}
            <div className="hunt-review-summary"><span><Swords size={19}/><strong>{formatNumber(significantKills)}</strong><small>kills válidas</small></span><span><Clock size={19}/><strong>{formatDuration(preview.summary.duration_seconds)}</strong><small>duração</small></span><span><Coins size={19}/><strong>{preview.summary.balance==null?'—':formatNumber(preview.summary.balance)}</strong><small>profit · gp</small></span></div>
            <div className="hunt-preview-tabs" role="tablist" aria-label="Conferir dados da hunt">{([['creatures','Criaturas',Swords],['loot','Itens',Archive],['details','Resumo',BarChart3]] as const).map(([key,label,Icon])=><button key={String(key)} id={`hunt-tab-${key}`} type="button" role="tab" disabled={busy} tabIndex={previewTab===key?0:-1} onKeyDown={event=>{const tabs=['creatures','loot','details'] as const;const position=tabs.indexOf(key);const next=event.key==='ArrowRight'?tabs[(position+1)%3]:event.key==='ArrowLeft'?tabs[(position+2)%3]:event.key==='Home'?tabs[0]:event.key==='End'?tabs[2]:null;if(next){event.preventDefault();setPreviewTab(next);document.getElementById(`hunt-tab-${next}`)?.focus()}}} aria-selected={previewTab===key} aria-controls="hunt-preview-panel" onClick={()=>setPreviewTab(key as typeof previewTab)}><Icon size={16}/>{String(label)}{key==='creatures'?<small>{preview.items.length}</small>:key==='loot'?<small>{preview.loot_items.length}</small>:null}</button>)}</div>
            <section id="hunt-preview-panel" role="tabpanel" aria-labelledby={`hunt-tab-${previewTab}`}>
            {previewTab==='creatures'&&<><p className="home-support">Ajuste as kills se houve bônus de Bestiary. As linhas destacadas avançam seu progresso.</p>
            <div className="preview-list">
              {preview.items.map((item) => {
                const key = huntItemKey(item);
                const projected=item.matched&&impact?.key===impactKey?impact.data.changes.find(c=>c.id===(item.boss_id??item.creature_id)&&c.catalog===(item.boss_id?'bosstiary':'bestiary')):undefined;
                const originalKills = huntItemKills(item);
                const value = previewEditValues[key] ?? String(originalKills);
                const parsedValue = Number(value);
              const validValue = Number.isInteger(parsedValue) && parsedValue >= 0;
              const projectedNewKills = item.matched && validValue ? item.previous_kills + parsedValue : null;
              const displayedSignificantKills = item.matched && !item.boss_id && validValue
                ? Math.min(parsedValue, Math.max(item.kills_required - item.previous_kills, 0))
                : null;
              const displayedKillsPerHour = validValue
                ? killsPerHour(parsedValue, preview.summary.duration_seconds)
                : item.kills_per_hour;

                return (
                  <div className={`preview-row hunt-edit-row ${item.matched ? "" : "unmatched"} ${(displayedSignificantKills ?? 0) > 0 ? "significant-kills" : ""}`} key={key}>
                    <div>
                      <strong>{item.name}</strong>
                      <span>
                        {item.matched
                          ? `${formatNumber(item.previous_kills)} + ${validValue ? formatNumber(parsedValue) : "-"} = ${
                            projectedNewKills == null ? "-" : formatNumber(projectedNewKills)
                          } / ${formatNumber(item.kills_required)} · ${item.boss_id ? "Bosstiary" : "Bestiary"} · ${
                              displayedSignificantKills == null
                                ? "-"
                                : `${formatNumber(displayedSignificantKills)} significativas`
                            } · ${
                              displayedKillsPerHour == null ? "-" : `${formatNumber(displayedKillsPerHour)} kills/h`
                            }`
                          : `${validValue ? formatNumber(parsedValue) : "-"} kills · ${
                              displayedKillsPerHour == null ? "-" : `${formatNumber(displayedKillsPerHour)} kills/h`
                            } · sem correspondência no catálogo`}
                      </span>
                      {projected&&<HuntPreviewProgress change={projected}/>}
                    </div>
                    <label className="hunt-kill-input">
                      <span>Kills a aplicar</span>
                      <input
                        type="number"
                        disabled={busy}
                        min="0"
                        step="1"
                        value={value}
                        onChange={(event) => setPreviewEditValues((current) => ({ ...current, [key]: event.target.value }))}
                      />
                    </label>
                  </div>
                );
              })}
            </div>
            <PawFurHuntConfirmation
              matches={preview.paw_fur_matches}
              selected={pawFurConfirm}
              onChange={(taskSlug, checked) => setPawFurConfirm((current) => ({ ...current, [taskSlug]: checked }))}
            /></>}
            {previewTab==='loot'&&<LootItemsPanel characterId={characterId} items={preview.loot_items} values={lootValues} onChange={setLootValues} disabled={busy} />}
            {previewTab==='details'&&<>            <div className="hunt-summary-grid detail-grid">
              <span>{formatNumber(editedTotalKills)} kills</span>
              <span>{formatNumber(significantKills)} kills significativas</span>
              <span>{formatDuration(preview.summary.duration_seconds)}</span>
              <span>{editedKillsPerHour == null ? "-" : `${formatNumber(editedKillsPerHour)} kills/h`}</span>
              <span>{preview.summary.matched_creatures} criaturas</span>
              <span>{formatNumber(preview.summary.looted_item_quantity)} itens</span>
              <span>Raw XP/h: {preview.summary.raw_xp_per_hour == null ? "Indisponível" : formatNumber(preview.summary.raw_xp_per_hour)}</span>
              <span>XP total: {preview.summary.xp_gain == null ? "Indisponível" : formatNumber(preview.summary.xp_gain)}</span>
              <span>Profit do analyser: {preview.summary.balance == null ? "Indisponível" : `${formatNumber(preview.summary.balance)} gps`}</span>
              <span>Moedas coletadas: {formatNumber(preview.summary.collected_gold)} gps</span>
            </div>
        {previewTab==='details'&&impact?.key===impactKey&&<div className="hunt-review-impact"><React.Suspense fallback={<CreatureLoading label="Preparando o impacto…"/>}><HuntImpactPanel key="preview" data={impact.data}/></React.Suspense></div>}
</>}
            </section>
          </>
        )}
      </div>
    </Dialog>
  );
}

type ProgressChangeEntry = {
  id: number; kind: string; title: string; created_at: string; undone_at: string | null; undo_of: number | null;
  can_undo: boolean; blocked_reason: string | null; affected_count: number; bestiary_delta: number; boss_delta: number;
  changes?: Array<{ name: string; kind: string; before: Record<string, number | boolean> | null; after: Record<string, number | boolean> | null }>;
};

function ProgressHistoryDialog({ characterId, characterName, onClose, onChanged }: {
  characterId: number; characterName: string; onClose: () => void; onChanged: () => Promise<void>;
}) {
  const [data, setData] = useState<{ items: ProgressChangeEntry[]; total: number } | null>(null);
  const [detail, setDetail] = useState<ProgressChangeEntry | null>(null);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const limit = 20;
  async function load() {
    setLoading(true);
    try { setData(await api(`/characters/${characterId}/changes?limit=${limit}&offset=${offset}`)); }
    catch (err) { setError(err instanceof Error ? err.message : "Falha ao carregar alterações"); }
    finally { setLoading(false); }
  }
  useEffect(() => { void load(); }, [characterId, offset]);
  async function inspect(entry: ProgressChangeEntry) {
    setBusy(true); setError(""); setConfirming(false); setNotice("");
    try { setDetail(await api(`/characters/${characterId}/changes/${entry.id}`)); }
    catch (err) { setError(err instanceof Error ? err.message : "Falha ao carregar detalhes"); }
    finally { setBusy(false); }
  }
  async function undo() {
    if (!detail || busy) return;
    setBusy(true); setError("");
    try {
      await api(`/characters/${characterId}/changes/${detail.id}/undo`, { method: "POST" });
      setDetail(null); setConfirming(false); setNotice("Alteração desfeita. O registro original e a reversão foram preservados.");
      await load();
      try { await onChanged(); } catch { setNotice("Alteração desfeita. Atualize o painel para recarregar os totais."); }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao desfazer");
      setConfirming(false);
      await load();
      try { setDetail(await api(`/characters/${characterId}/changes/${detail.id}`)); } catch { /* preserve the reviewed entry */ }
    } finally { setBusy(false); }
  }
  const kinds: Record<string, string> = { manual_bestiary: "Bestiary", manual_bosstiary: "Bosstiary", paw_fur: "Paw and Fur", hunt_import: "Importação", hunt_edit: "Edição de hunt", hunt_rollback: "Remoção de hunt", hunt_transfer_in: "Hunt recebida", hunt_transfer_out: "Hunt transferida", baseline: "Progresso inicial", undo: "Reversão" };
  const fields: Record<string, string> = { kills: "Kills", echo_warden_completed: "Echo Warden", animus_mastery: "Animus Mastery", completed_runs: "Tasks concluídas", boss_killed: "Boss da task", active: "Task ativa", present: "Registro da hunt" };
  const display = (value: number | boolean, key: string) => typeof value === "boolean" ? key === "present" ? value ? "Existe" : "Não existe" : value ? "Sim" : "Não" : formatNumber(value);
  return <Dialog title={`Alterações e recuperação · ${characterName}`} onClose={() => { if (!busy) onClose(); }}>
    <div className="dialog-stack">
      {error && <p role="alert" className="form-error">{error}</p>}
      {notice && <p role="status" className="form-success">{notice}</p>}
      {detail ? <>
        <button className="history-back" disabled={busy} onClick={() => { setDetail(null); setConfirming(false); setError(""); }}>← Voltar às alterações</button>
        <div className="change-detail-heading"><span className="change-tag">{kinds[detail.kind] ?? detail.kind} · #{detail.id}</span><h4>{detail.title}</h4><p>{new Date(detail.created_at).toLocaleString("pt-BR")}</p></div>
        <p className="change-help">{confirming ? "Confira os valores que serão restaurados antes de confirmar." : "Valores registrados no momento desta alteração."}</p>
        <div className="change-comparison" role="table" aria-label={confirming ? "Prévia da reversão" : "Antes e depois"}>
          <div className="change-comparison-header" role="row"><span role="columnheader">Registro</span><span role="columnheader">{confirming ? "Reverter de" : "Antes"}</span><span role="columnheader">{confirming ? "Restaurar para" : "Depois"}</span></div>
          {detail.changes?.flatMap((change, index) => {
            const keys = Array.from(new Set([...Object.keys(change.before ?? {}), ...Object.keys(change.after ?? {})]));
            return keys.flatMap(key => {
              const sample = change.after?.[key] ?? change.before?.[key] ?? 0;
              const before = change.before?.[key] ?? (typeof sample === "boolean" ? false : 0);
              const after = change.after?.[key] ?? (typeof sample === "boolean" ? false : 0);
              if (before === after) return [];
              return [<div role="row" key={`${index}:${key}`}><span role="cell"><strong>{change.name}</strong><small>{fields[key] ?? key}</small></span><span role="cell">{display(confirming ? after : before, key)}</span><span role="cell">{display(confirming ? before : after, key)}</span></div>];
            });
          })}
        </div>
        {!detail.can_undo && <p className="change-help change-blocked" role="status">{detail.blocked_reason}</p>}
        {confirming && <p className="change-help change-confirm-note">A reversão também ajustará os totais e, quando houver uma hunt envolvida, seu registro, itens e estatísticas. O servidor verificará novamente se há alterações posteriores.</p>}
        <div className="dialog-actions">
          {confirming ? <><button className="small-button" disabled={busy} onClick={() => setConfirming(false)}>Cancelar</button><button disabled={busy} onClick={() => void undo()}><RotateCcw size={16} />{busy ? "Desfazendo…" : "Confirmar reversão"}</button></> :
            <button disabled={busy || !detail.can_undo} onClick={() => setConfirming(true)}><RotateCcw size={16} /> Desfazer esta alteração</button>}
        </div>
      </> : <>
        <div className="change-intro"><div><p className="eyebrow">Seu progresso, com controle</p><h4>Histórico de alterações</h4><p>Revise ajustes e importações antes de desfazê-los.</p></div><button className="icon-button" title="Atualizar alterações" disabled={loading || busy} onClick={() => { setError(""); void load(); }}><RefreshCw size={17} className={loading ? "spin" : ""} /></button></div>
        <p className="change-help">O registro começa nesta atualização. Hunts antigas continuam disponíveis no Histórico de hunts. A importação do progresso offline é um ponto de partida e não pode ser desfeita aqui.</p>
        {loading && <CreatureLoading label="Carregando alterações…" />}
        {!loading && data?.items.length === 0 && <div className="change-empty"><History size={30} /><h4>Nenhuma alteração registrada ainda</h4><p>As próximas importações e ajustes deste personagem aparecerão aqui.</p></div>}
        <div className="change-list">{data?.items.map(entry => <article className="change-row" key={entry.id}>
          <span className={`change-icon ${entry.undone_at ? "is-undone" : ""}`}>{entry.kind === "undo" ? <RotateCcw size={19} /> : entry.kind.startsWith("hunt") ? <FileText size={19} /> : <ShieldCheck size={19} />}</span>
          <div><span className="change-tag">{kinds[entry.kind] ?? entry.kind} · #{entry.id}{entry.undone_at ? " · Desfeita" : ""}</span><strong>{entry.title}</strong><small>{new Date(entry.created_at).toLocaleString("pt-BR")} · {entry.affected_count} registros de progresso</small>
            <span className="change-deltas">{entry.bestiary_delta !== 0 && <span>{entry.bestiary_delta > 0 ? "+" : ""}{formatNumber(entry.bestiary_delta)} kills Bestiary</span>}{entry.boss_delta !== 0 && <span>{entry.boss_delta > 0 ? "+" : ""}{formatNumber(entry.boss_delta)} kills Bosstiary</span>}</span></div>
          <button className="small-button" disabled={busy} onClick={() => void inspect(entry)}>Ver alteração</button>
        </article>)}</div>
        {data && data.total > limit && <div className="change-pagination"><span>{offset + 1}–{Math.min(offset + limit, data.total)} de {data.total}</span><button className="small-button" disabled={loading || busy || offset === 0} onClick={() => setOffset(value => Math.max(0, value - limit))}>Anterior</button><button className="small-button" disabled={loading || busy || offset + limit >= data.total} onClick={() => setOffset(value => value + limit)}>Próxima</button></div>}
      </>}
    </div>
  </Dialog>;
}

function HuntHistoryPage({
  characterId,
  revision,
  onChanged,
  initialFocus,
  onBack,
}: {
  characterId: number;
  revision: number;
  onChanged: () => Promise<void>;
  initialFocus?:HuntHistoryFocus|null;
  onBack?:()=>void;
}) {
  const [imports, setImports] = useState<HuntImport[]>([]);
  const [detail, setDetail] = useState<HuntImportDetail | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [editValues, setEditValues] = useState<Record<string, string>>({});
  const [selectedImportId, setSelectedImportId] = useState<number | null>(null);
  const [detailTab, setDetailTab] = useState<"creatures" | "items">("creatures");
  const [busy, setBusy] = useState(false);
  const [listLoading, setListLoading] = useState(true);
  const historyStateKey='history:'+(initialFocus?initialFocus.since+':'+initialFocus.until+':'+(initialFocus.spotSlug??''):'all');
  const [page, setPage] = usePageState(historyStateKey+':page',1);
  const [pageSize, setPageSize] = usePageState('history:pageSize',25);
  const [total, setTotal] = useState(0);
  const [spotFilter, setSpotFilter] = usePageState(historyStateKey+':spotFilter',initialFocus?.spotSlug??"");
  const [periodFilter,setPeriodFilter]=usePageState<HuntHistoryFocus|null>(historyStateKey+':period',initialFocus??null);
  const [spotOptions, setSpotOptions] = useState<SpotOption[]>([]);
  const [spotOptionsError, setSpotOptionsError] = useState("");
  const [spotOptionsRevision, setSpotOptionsRevision] = useState(0);
  const [comparison, setComparison] = useState<SpotComparison | null>(null);
  const [spotDraft, setSpotDraft] = useState<string | null>(null);
  const listRequest = useRef(0);
  const detailRequest = useRef(0);
  const pages = Math.max(1, Math.ceil(total / pageSize));
  function closeDetail() { if (busy && detail) return; const previous = selectedImportId; detailRequest.current++; setDetail(null); setSelectedImportId(null); setBusy(false); requestAnimationFrame(() => document.querySelector<HTMLButtonElement>(`[data-hunt-detail="${previous}"]`)?.focus()); }


  async function loadImports() {
    const id = ++listRequest.current;
    const periodQuery=periodFilter?'&'+new URLSearchParams({since:periodFilter.since,until:periodFilter.until}).toString():'';
    setListLoading(true); setError("");
    try {
      const payload = await api<{items: HuntImport[]; total: number; comparison: SpotComparison | null}>(`/characters/${characterId}/hunt-analyser/history?page=${page}&page_size=${pageSize}&spot_slug=${encodeURIComponent(spotFilter)}${periodQuery}`);
      if (id !== listRequest.current) return;
      const lastPage = Math.max(1, Math.ceil(payload.total / pageSize));
      if (page > lastPage) { setPage(lastPage); return; }
      setImports(payload.items); setTotal(payload.total); setComparison(payload.comparison);
    } catch (err) {
      if (id === listRequest.current) setError(err instanceof Error ? err.message : "Falha ao carregar histórico");
    } finally { if (id === listRequest.current) setListLoading(false); }
  }

  async function loadDetail(importId: number) {
    const id = ++detailRequest.current;
    setSelectedImportId(importId); setDetail(null);
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const payload = await api<HuntImportDetail>(`/characters/${characterId}/hunt-analyser/imports/${importId}`);
      if (id !== detailRequest.current) return;
      setSpotDraft(payload.spot_slug ?? null);
      setDetail(payload);
      setDetailTab("creatures");
      setSelectedImportId(importId);
      setEditValues(editValuesFromHunt(payload));
    } catch (err) {
      if (id === detailRequest.current) setError(err instanceof Error ? err.message : "Falha ao carregar detalhe");
    } finally {
      if (id === detailRequest.current) setBusy(false);
    }
  }

  async function rollbackImport(importId: number) {
    setBusy(true);
    setError("");
    try {
      await api(`/characters/${characterId}/hunt-analyser/imports/${importId}/rollback`, {
        method: "DELETE",
      });
      setDetail(null);
      setSelectedImportId(null);
      await loadImports();
      await onChanged();
      setNotice("Hunt removida do progresso");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao remover hunt");
    } finally {
      setBusy(false);
    }
  }

  async function updateImportItem(item: HuntPreviewItem) {
    if (!detail) return;
    const key = huntItemKey(item);
    const rawValue = editValues[key] ?? String(huntItemKills(item));
    const parsedKills = Number(rawValue);
    if (!Number.isInteger(parsedKills) || parsedKills < 0) {
      setError("Informe um número de kills válido para este mob");
      return;
    }

    setBusy(true);
    setError("");
    setNotice("");
    try {
      const payload = await api<HuntImportEditResponse>(
        `/characters/${characterId}/hunt-analyser/imports/${detail.id}/items`,
        {
          method: "PATCH",
          body: JSON.stringify({
            creature_id: item.matched ? item.creature_id : undefined,
            name: item.name,
            kills: parsedKills,
          }),
        },
      );
      setDetail(payload.import);
      setEditValues(editValuesFromHunt(payload.import));
      await loadImports();
      await onChanged();
      setNotice(`${payload.updated.name}: ${formatNumber(payload.updated.old_hunt_kills)} para ${formatNumber(payload.updated.new_hunt_kills)} kills`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao editar mob da hunt");
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    void loadImports();
    return () => { listRequest.current++; };
  }, [characterId, page, pageSize, spotFilter, periodFilter, revision]);
  useEffect(() => {
    let stopped = false;
    setSpotOptionsError("");
    void api<SpotOption[]>(`/characters/${characterId}/hunt-analyser/spots`).then(rows => {if (!stopped) setSpotOptions(rows)}).catch(err => {if (!stopped) setSpotOptionsError(err instanceof Error ? err.message : "Não foi possível carregar os locais.")});
    return () => { stopped = true; };
  }, [characterId, total, spotOptionsRevision]);
  useEffect(() => () => { detailRequest.current++; }, []);
  useEffect(() => { if (selectedImportId !== null) requestAnimationFrame(() => document.querySelector<HTMLButtonElement>('[aria-label="Detalhes da Hunt"] button')?.focus()); }, [selectedImportId]);

  const pagination = (<div className="history-pagination"><span>{total} hunts registradas · Página {page} de {pages}</span><label>Exibir <select aria-label="Hunts por página" value={pageSize} disabled={listLoading || busy} onChange={e => {setPageSize(Number(e.target.value));setPage(1);}}>{[10,25,50].map(size => <option key={size} value={size}>{size}</option>)}</select></label><button type="button" className="small-button" disabled={listLoading || busy || page<=1} onClick={() => setPage(p => p-1)}>Anterior</button><button type="button" className="small-button" disabled={listLoading || busy || page>=pages} onClick={() => setPage(p => p+1)}>Próxima</button></div>);

  return (
    <section className="hunt-history-page" aria-label="Histórico de hunts">
      <div className="home-card-heading"><div><h3><History size={21} /> Suas sessões</h3><p className="home-support">Compare os resumos e abra uma sessão para consultar criaturas e itens.</p></div><button type="button" className="small-button" disabled={listLoading || busy} onClick={() => void loadImports()}><RefreshCw size={15}/> Atualizar</button></div>
      {(periodFilter||initialFocus?.returnTo==='dashboard')&&<section className="history-period-focus" aria-label="Período filtrado"><div><strong>{periodFilter?.label??'Todas as hunts'}</strong><small>{periodFilter?'Filtro pela data de importação. Resumo, comparação e paginação usam somente este período.':'Todos os períodos. Use os filtros ou volte ao Dashboard.'}</small></div>{periodFilter&&<button type="button" className="secondary" disabled={busy||listLoading} onClick={()=>{setPeriodFilter(null);setSpotFilter('');setPage(1)}}>Limpar filtros</button>}{onBack&&<button type="button" className="secondary" disabled={busy} onClick={onBack}>{initialFocus?.returnTo==='dashboard'?'Voltar ao Dashboard':'Voltar ao comparativo'}</button>}</section>}
      <label className="history-spot-filter">Filtrar e comparar por local<select aria-label="Filtrar histórico por spot" value={spotFilter} disabled={listLoading || busy} onChange={e => {setSpotFilter(e.target.value);setPage(1);}}><option value="">Todos os locais</option><option value="none">Sem associação</option>{spotOptions.filter(spot => spot.hunt_count || spot.slug === spotFilter).map(spot => <option key={spot.slug} value={spot.slug}>{spot.name}{periodFilter?"":` (${spot.hunt_count})`}</option>)}</select></label>
      <p className="home-support">Selecione um local associado para comparar suas sessões. Para associar uma hunt antiga ou corrigir o local, abra os detalhes dela.</p>
      {spotOptionsError && <p className="form-error" role="alert">{spotOptionsError}<button className="small-button" onClick={() => setSpotOptionsRevision(v => v+1)}>Recarregar locais</button></p>}
      {!listLoading && comparison && <HuntSpotComparison data={comparison} />}
      <div className="dialog-stack">
        {error && <p role="alert" className="form-error">{error} {!selectedImportId && <button className="small-button" onClick={() => void loadImports()}>Tentar novamente</button>}</p>}
        {notice && <p className="form-success">{notice}</p>}
        {listLoading && <CreatureLoading label="Buscando suas hunts…" />}
        {!listLoading && !error && imports.length === 0 && <p className="empty dark">{periodFilter?'Nenhuma hunt encontrada neste período e local.':'Nenhuma Hunt importada para este personagem.'}</p>}
        {selectedImportId !== null && (
          <Dialog title="Detalhes da Hunt" onClose={closeDetail}>
          {error && <p className="form-error" role="alert">{error}<button className="small-button" disabled={busy} onClick={() => void loadDetail(selectedImportId)}>Tentar novamente</button></p>}
          {!detail && busy && <CreatureLoading label="Abrindo a sessão…" />}
          {detail && <>
          <section className="hunt-detail dialog-stack wide">
            <HuntTransferPanel characterId={characterId} huntId={detail.id} request={api} onBusyChange={setBusy} onTransferred={async () => {
              detailRequest.current++; setDetail(null); setSelectedImportId(null);
              await loadImports(); await onChanged(); setNotice("Origem corrigida. A transferência respeitou as contagens já registradas no destino.");
            }}/>
            <HuntSpotSelector characterId={characterId} request={api} value={spotDraft} onChange={setSpotDraft} disabled={busy} />
            <button type="button" className="small-button" disabled={busy || spotDraft === (detail.spot_slug ?? null)} onClick={async () => {
              setBusy(true); setError("");
              try {
                const saved = await api<{spot_slug:string|null;spot:SpotOption|null}>(`/characters/${characterId}/hunt-analyser/imports/${detail.id}/spot`, {method:"PATCH",body:JSON.stringify({spot_slug:spotDraft})});
                setDetail(current => current ? {...current,...saved} : current); await loadImports();
                setSpotOptions(await api<SpotOption[]>(`/characters/${characterId}/hunt-analyser/spots`));
                setNotice("Local da hunt atualizado.");
              } catch (err) {setError(err instanceof Error ? err.message : "Não foi possível associar o local.");}
              finally {setBusy(false);}
            }}>Salvar local</button>
            <div className="section-heading">
              <FileText size={18} />
              <h3>Detalhe da Hunt</h3>
            </div>
            <div className="hunt-summary-grid detail-grid">
              <span>Sessão {detail.summary.session || "-"}</span>
              <span>{formatDuration(detail.summary.duration_seconds)}</span>
              <span>{detail.summary.kills_per_hour == null ? "-" : `${formatNumber(detail.summary.kills_per_hour)} kills/h`}</span>
              <span>Raw XP/h {detail.summary.raw_xp_per_hour == null ? "Indisponível" : formatNumber(detail.summary.raw_xp_per_hour)}</span>
              <span>Profit {detail.summary.balance == null ? "Indisponível" : formatNumber(detail.summary.balance)}</span>
              <span>XP {detail.summary.xp_gain == null ? "-" : formatNumber(detail.summary.xp_gain)}</span>
              <span>Loot {detail.summary.loot == null ? "-" : formatNumber(detail.summary.loot)}</span>
              <span>Supplies {detail.summary.supplies == null ? "-" : formatNumber(detail.summary.supplies)}</span>
              <span>{formatNumber(detail.summary.looted_item_quantity)} itens</span>
              <span>{formatNumber(detail.summary.significant_kills)} kills significativas</span>
              <span>Moedas coletadas: {formatNumber(detail.summary.collected_gold)} gps</span>
            </div>
            <div className="dialog-actions" role="tablist" aria-label="Dados da hunt">
              <button type="button" role="tab" aria-selected={detailTab === "creatures"} onClick={() => setDetailTab("creatures")}><Swords size={16} /> Criaturas</button>
              <button type="button" role="tab" aria-selected={detailTab === "items"} onClick={() => setDetailTab("items")}><Archive size={16} /> Itens</button>
            </div>
            {detailTab === "creatures" && <div className="preview-list">
              {detail.items.map((item) => {
                const key = huntItemKey(item);
                const originalKills = huntItemKills(item);
                const value = editValues[key] ?? String(originalKills);
                const parsedValue = Number(value);
                const changed = Number.isInteger(parsedValue) && parsedValue >= 0 && parsedValue !== originalKills;

                return (
                  <div className={`preview-row hunt-edit-row ${item.matched ? "" : "unmatched"}`} key={key}>
                    <div>
                      <strong>{item.name}</strong>
                      <span>
                        {item.matched
                          ? `${formatNumber(item.previous_kills)} para ${formatNumber(item.new_kills)} no total atual · ${
                              item.kills_per_hour == null ? "-" : `${formatNumber(item.kills_per_hour)} kills/h`
                            }`
                          : "sem correspondência no catálogo"}
                      </span>
                    </div>
                    <label className="hunt-kill-input">
                      <span>Kills na hunt</span>
                      <input
                        type="number"
                        min="0"
                        step="1"
                        value={value}
                        onChange={(event) => setEditValues((current) => ({ ...current, [key]: event.target.value }))}
                      />
                    </label>
                    <button type="button" className="small-button" disabled={busy || !changed} onClick={() => void updateImportItem(item)}>
                      Salvar
                    </button>
                  </div>
                );
              })}
            </div>}
            {detailTab === "items" && <LootItemsPanel characterId={characterId} items={detail.loot_items} disabled={busy} onSave={async updates => {
              const updated = await api<HuntImportDetail>(`/characters/${characterId}/hunt-analyser/imports/${detail.id}/loot-items`, { method: "PATCH", body: JSON.stringify({ updates }) });
              setDetail(updated);
              await loadImports();
              await onChanged();
            }} />}
          </section>
          </>}
          </Dialog>
        )}
        {!listLoading && total > 0 && pagination}
        {!listLoading && comparison && imports.length > 0 && <div className="table-card history-comparison-table"><table><thead><tr><th>Sessão</th><th>Duração</th><th>Raw XP/h</th><th>XP total</th><th>Profit</th><th>Kills válidas/h</th><th>Detalhes</th></tr></thead><tbody>{imports.map(item => <tr key={item.id}><td>{item.summary.session_data ?? formatDateTime(item.created_at)}</td><td>{formatDuration(item.summary.duration_seconds)}</td><td>{item.summary.raw_xp_per_hour == null ? "—" : formatNumber(item.summary.raw_xp_per_hour)}</td><td>{item.summary.xp_gain == null ? "—" : formatNumber(item.summary.xp_gain)}</td><td>{item.summary.balance == null ? "—" : `${formatNumber(item.summary.balance)} gps`}</td><td>{item.summary.significant_kills_known!==false && item.summary.duration_seconds > 0 ? formatNumber(Math.round(item.summary.significant_kills * 3600/item.summary.duration_seconds)) : "—"}</td><td><button className="small-button" disabled={busy} data-hunt-detail={item.id} onClick={() => void loadDetail(item.id)}>Abrir</button></td></tr>)}</tbody></table></div>}
        {!listLoading && !comparison && imports.length > 0 && (
          <div className="hunt-history-list">
            {imports.map((item) => (
              <article className={`hunt-history-item ${selectedImportId === item.id ? "selected" : ""}`} key={item.id}>
                <div>
                  <strong>{item.spot?.name ?? "Sem local definido"} · {formatDateTime(item.created_at)}</strong>
                  <span>{item.summary.session_data || item.summary.session || "Sessão sem horário informado"}</span>
                </div>
                <div className="hunt-summary-grid">
                  <span>{formatNumber(item.summary.total_kills)} kills</span>
                  <span>{item.summary.significant_kills_known===false?"Kills significativas indisponíveis":`${formatNumber(item.summary.significant_kills)} kills significativas`}</span>
                  <span>{formatDuration(item.summary.duration_seconds)}</span>
                  <span>{item.summary.kills_per_hour == null ? "-" : `${formatNumber(item.summary.kills_per_hour)} kills/h`}</span>
                  <span>{item.summary.matched_creatures} criaturas</span>
                  <span className={item.summary.unmatched_creatures ? "warn-text" : ""}>
                    {item.summary.unmatched_creatures} sem match
                  </span>
                  <span>{formatNumber(item.summary.looted_item_quantity)} itens</span>
                  <span>Moedas coletadas: {formatNumber(item.summary.collected_gold)} gps</span>
                  <span>Raw XP/h {item.summary.raw_xp_per_hour == null ? "Indisponível" : formatNumber(item.summary.raw_xp_per_hour)}</span>
                  <span>XP total {item.summary.xp_gain == null ? "Indisponível" : formatNumber(item.summary.xp_gain)}</span>
                  <span>Kills válidas/h {item.summary.significant_kills_known!==false && item.summary.duration_seconds > 0 ? formatNumber(Math.round(item.summary.significant_kills * 3600 / item.summary.duration_seconds)) : "Indisponível"}</span>
                  <span>Profit {item.summary.balance == null ? "-" : formatNumber(item.summary.balance)}</span>
                </div>
                <div className="dialog-actions">
                  <button type="button" className="small-button" data-hunt-detail={item.id} disabled={busy} onClick={() => void loadDetail(item.id)}>
                    {selectedImportId === item.id ? "Atualizar detalhes" : "Ver detalhes"}
                  </button>
                  <button type="button" className="danger-button" disabled={busy} onClick={() => void rollbackImport(item.id)}>
                    <RotateCcw size={15} />
                    Remover do progresso
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
        {(!listLoading || total > 0) && pagination}
      </div>
    </section>
  );
}

function LootTrackerDialog({ characterId, onClose }: { characterId: number; onClose: () => void }) {
  const [valuation, setValuation] = useState<Valuation>("npc");
  const [data, setData] = useState<LootTrackerResponse | null>(null);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(25);
  const [buyerFilter, setBuyerFilter] = useState("all");
  const [statistics, setStatistics] = useState(false);
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState("quantity");
  const [relevanceFilter, setRelevanceFilter] = useState("all");
  const [groupByNpc, setGroupByNpc] = useState(true);
  const [loading, setLoading] = useState(true);
  const [syncingValues, setSyncingValues] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => setPage(1), [query, sort, relevanceFilter, buyerFilter, pageSize, valuation]);
  useEffect(() => {
    setLoading(true);
    setError("");
    void api<LootTrackerResponse>(`/characters/${characterId}/hunt-analyser/loot-items`)
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Falha ao carregar itens"))
      .finally(() => setLoading(false));
  }, [characterId]);

  const rows = useMemo(() => {
    const normalizedQuery = query.trim().toLocaleLowerCase("pt-BR");
    const filtered = (data?.items ?? []).filter((item) => {
      const matchesQuery = item.name.toLocaleLowerCase("pt-BR").includes(normalizedQuery);
      const matchesRelevance = relevanceFilter === "all"
        || (relevanceFilter === "relevant" && item.is_relevant)
        || (relevanceFilter === "npc_sale_only" && item.npc_sale_only)
        || item.relevance.some((tag) => tag.key === relevanceFilter);
      return matchesQuery && matchesRelevance && matchesNpcBuyer(item.npc_buyers, buyerFilter);
    });
    return [...filtered].sort((a, b) => {
      if (sort === "name") return a.name.localeCompare(b.name, "pt-BR");
      if (sort === "hunts") return b.hunt_count - a.hunt_count || b.total_amount - a.total_amount;
      if (sort === "rate") return (b.amount_per_hour ?? -1) - (a.amount_per_hour ?? -1) || b.total_amount - a.total_amount;
      if (sort === "recent") return new Date(b.last_seen_at).getTime() - new Date(a.last_seen_at).getTime();
      if (sort === "npc_value") return (unitLootValue(b, valuation) == null ? -1 : unitLootValue(b, valuation)! * b.total_amount) - (unitLootValue(a, valuation) == null ? -1 : unitLootValue(a, valuation)! * a.total_amount);
      return b.total_amount - a.total_amount || a.name.localeCompare(b.name, "pt-BR");
    });
  }, [data, query, relevanceFilter, sort, buyerFilter, valuation]);
  const pages = Math.max(1, Math.ceil(rows.length / pageSize));
  const currentPage = Math.min(page, pages);
  const visibleRows = rows.slice((currentPage - 1) * pageSize, currentPage * pageSize);

  const npcGroups = useMemo(() => {
    if (!groupByNpc) return [{ name: "", value: 0, items: visibleRows }];
    const grouped = new Map<string, LootTrackerItem[]>();
    visibleRows.forEach((item) => {
      const key = preferredNpcGroup(item.npc_buyers);
      grouped.set(key, [...(grouped.get(key) ?? []), item]);
    });
    return [...grouped.entries()]
      .map(([name, items]) => ({
        name,
        items,
        value: items.reduce((total, item) => total + ((unitLootValue(item, valuation) ?? 0) * item.total_amount), 0),
      }))
      .sort((a, b) => b.value - a.value || a.name.localeCompare(b.name, "pt-BR"));
  }, [groupByNpc, rows, currentPage, pageSize, valuation]);

  async function syncNpcValues() {
    setSyncingValues(true);
    setError("");
    try {
      await api(`/characters/${characterId}/hunt-analyser/loot-items/npc-values/sync`, { method: "POST" });
      setData(await api<LootTrackerResponse>(`/characters/${characterId}/hunt-analyser/loot-items`));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao atualizar valores de NPC");
    } finally {
      setSyncingValues(false);
    }
  }

  return (
    <Dialog title="Itens coletados" onClose={onClose}>
      <div className={`dialog-stack wide loot-tracker ${statistics ? "show-statistics" : "compact-statistics"}`}>
        {loading && <CreatureLoading label="Carregando itens..." />}
        {error && <p className="form-error">{error}</p>}
        {data && (
          <>
            <div className="collected-overview" aria-label="Resumo dos itens coletados">
              <article><Archive size={22}/><div><small>Itens diferentes</small><strong>{formatNumber(data.summary.tracked_item_types)}</strong></div></article>
              <article><Sparkles size={22}/><div><small>Relevantes</small><strong>{formatNumber(data.summary.relevant_item_types)}</strong></div></article>
              <article><BarChart3 size={22}/><div><small>Hunts com loot</small><strong>{formatNumber(data.summary.hunts_with_loot)}</strong></div></article>
              <article><TrendingUp size={22}/><div><small>Estimativa em NPC</small><strong>{data.summary.priced_item_types?formatNumber(data.summary.estimated_npc_value):'—'} <small>{data.summary.priced_item_types?'gp':'Sem referência'}</small></strong></div></article>
            </div>
            <details className="collected-extra-summary"><summary>Ver totais e cobertura dos preços</summary><div className="hunt-summary-grid detail-grid"><span>{formatNumber(data.summary.total_item_quantity)} unidades coletadas</span><span>{formatDuration(data.summary.total_duration_seconds)} registradas</span><span>{formatNumber(data.summary.estimated_market_value??0)} gp · Market informado</span><span>{data.summary.market_priced_item_types??0} tipos com referência de market</span><span>{formatNumber(data.summary.priced_item_types)} tipos com preço de NPC</span><span>{formatNumber(data.summary.npc_sale_only_value)} gp em itens de venda direta</span></div></details>
            <div className="collected-search search-box"><Search size={17}/><input value={query} onChange={event=>setQuery(event.target.value)} placeholder="Buscar item coletado" aria-label="Buscar item coletado"/></div>
            <details className="collected-controls"><summary>Filtros e visualização <span>{valuationLabels[valuation]} · {statistics?'Tabela':'Cards'}</span></summary><div className="dialog-stack">
            <div className="loot-market-reference"><label>Referência da estimativa<select aria-label="Referência de valor dos itens acumulados" value={valuation} onChange={event => setValuation(event.target.value as Valuation)}><option value="npc">Preço de NPC</option><option value="market">Referência de market</option><option value="best">Maior referência disponível</option></select></label><details><summary>Como estimamos os valores</summary><p>Referências de market salvas neste personagem. Estimativas antes das taxas; não alteram o loot ou o balance do Hunt Analyser.</p></details></div>
            <div className="loot-value-actions">
              <button type="button" onClick={() => void syncNpcValues()} disabled={syncingValues}>
                <RefreshCw size={16} className={syncingValues ? "spin" : ""} />
                {syncingValues ? "Consultando preços..." : "Atualizar valores de NPC"}
              </button>
              <label className="inline-check"><input type="checkbox" checked={statistics} onChange={event => setStatistics(event.target.checked)} /> Exibir tabela detalhada</label>
              <label className="inline-check">
                <input type="checkbox" checked={groupByNpc} onChange={(event) => setGroupByNpc(event.target.checked)} />
                Agrupar pelo melhor comprador
              </label>
            </div>
            <div className="loot-tracker-toolbar">
              <select aria-label="Ordenar itens coletados" value={sort} onChange={(event) => setSort(event.target.value)}>
                <option value="quantity">Maior quantidade</option>
                <option value="rate">Maior quantidade/h</option>
                <option value="hunts">Mais hunts</option>
                <option value="recent">Mais recente</option>
                <option value="npc_value">Maior valor estimado</option>
                <option value="name">Nome A-Z</option>
              </select>
              <select aria-label="Uso dos itens coletados" value={relevanceFilter} onChange={(event) => setRelevanceFilter(event.target.value)}>
                <option value="all">Todos os itens</option>
                <option value="relevant">Somente relevantes</option>
                <option value="weekly_task">Delivery Tasks</option>
                <option value="imbuement">Imbuements</option><option value="loot_value">Destaques de loot</option>
                <option value="npc_sale_only">Venda direta para NPC</option>
              </select>
            </div>
            <div className="loot-manager-results"><label>Comprador<select aria-label="Comprador dos itens acumulados" value={buyerFilter} onChange={event => setBuyerFilter(event.target.value)}><option value="all">Todos os compradores</option><option value="djinn_green">Djinn verdes · Alesar / Yaman</option><option value="djinn_blue">Djinn azuis · Nah’Bob / Haroun</option>{Array.from(new Set((data.items ?? []).flatMap(item => item.npc_buyers ?? []))).sort().map(name => <option key={name}>{name}</option>)}</select></label><span>{rows.length} tipos · {formatNumber(rows.reduce((sum, item) => sum + ((unitLootValue(item, valuation) ?? 0) * item.total_amount), 0))} gps nos resultados</span><label>Exibir<select aria-label="Itens por página" value={pageSize} onChange={event => setPageSize(Number(event.target.value))}><option>25</option><option>50</option><option>100</option></select></label></div>
            </div></details>
            {rows.length === 0 ? (
              <p className="empty dark">Nenhum item encontrado no histórico de hunts.</p>
            ) : (
              !statistics ? <div className="collected-groups">{npcGroups.map(group=><section key={group.name||'all'}>{groupByNpc&&<header className="collected-group-heading"><h4>{group.name}</h4><span>{formatNumber(group.value)} gp nesta página</span></header>}<div className="collected-grid">{group.items.map(item=>{
                const price=unitLootValue(item,valuation);return <article className="collected-item" key={item.name}>
                  <header><LootItemAvatar characterId={characterId} name={item.name}/><div><h4>{item.name}</h4><small>{formatNumber(item.hunt_count)} hunts · {item.amount_per_hour==null?'Sem duração registrada':`${formatNumber(item.amount_per_hour)}/h`}</small></div></header>
                  <div className="collected-item-values"><div><small>Coletados</small><strong>{formatNumber(item.total_amount)} <small>un.</small></strong></div><div><small>Valor estimado</small><strong>{price==null?'Sem referência':`${formatNumber(price*item.total_amount)} gp`}</strong><small>{price==null?'Cadastre uma cotação no Mercado':`${formatNumber(price)} gp/un. · ${valuationLabels[valuation]}`}</small></div></div>
                  <div className="loot-relevance-list">{item.npc_sale_only&&<span className="loot-relevance-tag npc-sale">Venda NPC</span>}{item.relevance.map(tag=><span key={tag.key} className={`loot-relevance-tag ${tag.key}`} title={tag.detail}>{tag.label}</span>)}</div>
                  <footer><span title={item.npc_buyers?.join(', ')}>{djinnLabel(item.npc_buyers)||item.npc_buyers?.join(' / ')||'Comprador não cadastrado'}</span><button className="secondary small-button" onClick={()=>openMarket(item.name)}>Ver cotações <ChevronRight size={14}/></button></footer>
                  <details><summary>Detalhes e usos</summary><div><small>Melhor hunt: {formatNumber(item.max_amount_in_hunt)} un. · Média/hunt: {formatNumber(item.average_per_hunt)}</small><small>Último registro: {formatDateTime(item.last_seen_at)}</small>{item.npc_source_url&&<a href={item.npc_source_url} target="_blank" rel="noreferrer">Consultar compradores NPC</a>}{item.relevance.map(tag=><p key={tag.key}>{tag.source_url?<a href={tag.source_url} target="_blank" rel="noreferrer">{tag.label}</a>:<strong>{tag.label}</strong>} · {tag.detail}</p>)}</div></details>
                </article>})}</div></section>)}</div> :
              <div className="loot-tracker-table-wrap">
                <table className="loot-tracker-table">
                  <thead>
                    <tr>
                      <th>Item</th>
                      <th>Total</th>
                      <th>Hunts</th>
                      <th>Por hora</th>
                      <th>Média/hunt</th>
                      <th>Melhor hunt</th>
                      <th>NPC / Market</th>
                      <th>Estimativa · {valuationLabels[valuation]}</th>
                      <th>Melhor comprador</th>
                      <th>Último registro</th>
                    </tr>
                  </thead>
                  <tbody>
                    {npcGroups.map((group) => (
                      <React.Fragment key={group.name || "all"}>
                        {groupByNpc && (
                          <tr className="loot-npc-group-row">
                            <td colSpan={10}>
                              <strong>{group.name}</strong>
                              <span>{formatNumber(group.value)} gps nesta página</span>
                            </td>
                          </tr>
                        )}
                        {group.items.map((item) => (
                          <tr key={item.name}>
                        <td>
                          <div className="loot-tracker-name">
                            <LootItemAvatar characterId={characterId} name={item.name} />
                            <div>
                              <strong>{item.name}</strong>
                              {item.npc_sale_only && (
                                <div className="loot-relevance-list">
                                  <span className="loot-relevance-tag npc-sale" title="Sem outro uso catalogado; venda sugerida ao NPC indicado">
                                    Venda NPC
                                  </span>
                                </div>
                              )}
                              {item.relevance.length > 0 && (
                                <div className="loot-relevance-list">
                                  {item.relevance.map((tag) => tag.key === "loot_value" ? <span key={`${item.name}-${tag.key}`} className="loot-relevance-tag loot_value" title={tag.detail}>{tag.label}</span> : (
                                    <a
                                      className={`loot-relevance-tag ${tag.key}`}
                                      href={tag.source_url}
                                      key={`${item.name}-${tag.key}`}
                                      rel="noreferrer"
                                      target="_blank"
                                      title={tag.detail}
                                    >
                                      {tag.label}{tag.key === "imbuement" || tag.key === "weekly_task" ? `: ${tag.detail}` : ""}
                                    </a>
                                  ))}
                                </div>
                              )}
                            </div>
                          </div>
                        </td>
                        <td>{formatNumber(item.total_amount)}</td>
                        <td>{formatNumber(item.hunt_count)}</td>
                        <td>{item.amount_per_hour == null ? "-" : formatNumber(item.amount_per_hour)}</td>
                        <td>{new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 2 }).format(item.average_per_hunt)}</td>
                        <td>{formatNumber(item.max_amount_in_hunt)}</td>
                        <td><small>NPC: {item.unit_npc_value == null ? "Não informado" : `${formatNumber(item.unit_npc_value)} gps/un.`}</small><button className="home-text-button" onClick={()=>openMarket(item.name)}>Ver cotações</button></td>
                        <td className="loot-value-cell">{unitLootValue(item, valuation) == null ? "Sem referência" : `${formatNumber(unitLootValue(item, valuation)! * item.total_amount)} gps`}</td>
                        <td>
                          {djinnLabel(item.npc_buyers) && <small className="loot-djinn-label">{djinnLabel(item.npc_buyers)}</small>}
                          {item.npc_buyers?.length ? (
                            item.npc_source_url ? (
                              <a href={item.npc_source_url} rel="noreferrer" target="_blank">{item.npc_buyers.join(", ")}</a>
                            ) : item.npc_buyers.join(", ")
                          ) : "-"}
                        </td>
                        <td>{formatDateTime(item.last_seen_at)}</td>
                          </tr>
                        ))}
                      </React.Fragment>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            <div className="community-pagination"><span>{rows.length} tipos encontrados</span><button className="secondary small-button" disabled={currentPage <= 1} onClick={() => setPage(currentPage - 1)}>Anterior</button><span>{currentPage} / {pages}</span><button className="secondary small-button" disabled={currentPage >= pages} onClick={() => setPage(currentPage + 1)}>Próxima</button></div>
          </>
        )}
      </div>
    </Dialog>
  );
}

function LootItemAvatar({ characterId, name }: { characterId: number; name: string }) {
  const [failed, setFailed] = useState(false);
  return (
    <span className="loot-item-avatar" aria-hidden="true">
      {failed ? (
        <Archive size={18} />
      ) : (
        <img
          src={`${API_BASE}/characters/${characterId}/hunt-analyser/item-sprites/${encodeURIComponent(name)}`}
          alt=""
          loading="lazy"
          onError={() => setFailed(true)}
        />
      )}
    </span>
  );
}

function LootItemsPanel({ characterId, items, values, onChange, onSave, disabled }: { characterId: number; items: HuntLootItem[]; values?: Record<string,string>; onChange?: (values: Record<string,string>) => void; onSave?: (updates: {name:string;amount:number}[]) => Promise<void>; disabled?: boolean }) {
  return <HuntLootPanel characterId={characterId} apiBase={API_BASE} items={items} values={values} onChange={onChange} onSave={onSave} disabled={disabled} />;
}

function PawFurHuntConfirmation({
  matches,
  selected,
  onChange,
}: {
  matches: PawFurHuntMatch[];
  selected: Record<string, boolean>;
  onChange: (taskSlug: string, checked: boolean) => void;
}) {
  if (matches.length === 0) {
    return null;
  }

  return (
    <section className="paw-confirm-panel">
      <div className="section-heading">
        <PawPrint size={18} />
        <h3>Confirmar Paw and Fur</h3>
      </div>
      <div className="paw-confirm-list">
        {matches.map((match) => (
          <label className="paw-confirm-row" key={match.task_slug}>
            <input
              type="checkbox"
              checked={Boolean(selected[match.task_slug])}
              disabled={match.applied_kills <= 0}
              onChange={(event) => onChange(match.task_slug, event.target.checked)}
            />
            <div>
              <strong>{match.task_name}</strong>
              <span>
                {formatNumber(match.current_kills)} + {formatNumber(match.applied_kills)} ={" "}
                {formatNumber(match.new_kills)} / {formatNumber(match.amount)}
              </span>
              <span>
                Detectado:{" "}
                {match.matched_creatures.map((creature) => `${formatNumber(creature.kills)}x ${creature.name}`).join(", ")}
              </span>
            </div>
          </label>
        ))}
      </div>
    </section>
  );
}

function huntItemKey(item: HuntPreviewItem): string {
  return item.matched ? (item.boss_id ? `boss:${item.boss_id}` : `creature:${item.creature_id}`) : `name:${item.name}`;
}

function huntItemKills(item: HuntPreviewItem): number {
  return item.matched ? item.added_kills : item.kills;
}

function editValuesFromHuntItems(items: HuntPreviewItem[]): Record<string, string> {
  return Object.fromEntries(items.map((item) => [huntItemKey(item), String(huntItemKills(item))]));
}

function significantKillsFromPreview(items: HuntPreviewItem[], values: Record<string, string>): number {
  return items.reduce((total, item) => {
    if (!item.matched || item.boss_id) return total;
    const kills = Number(values[huntItemKey(item)] ?? item.added_kills);
    if (!Number.isInteger(kills) || kills < 0) return total;
    return total + Math.min(kills, Math.max(item.kills_required - item.previous_kills, 0));
  }, 0);
}

function editValuesFromHunt(detail: HuntImportDetail): Record<string, string> {
  return editValuesFromHuntItems(detail.items);
}

function buildPreviewAdjustments(
  items: HuntPreviewItem[],
  values: Record<string, string>,
): Array<{ creature_id?: number; name: string; kills: number }> | null {
  const adjustments: Array<{ creature_id?: number; name: string; kills: number }> = [];
  for (const item of items) {
    const originalKills = huntItemKills(item);
    const value = values[huntItemKey(item)] ?? String(originalKills);
    const kills = Number(value);
    if (!Number.isInteger(kills) || kills < 0) {
      return null;
    }
    if (kills === originalKills) {
      continue;
    }
    adjustments.push({
      creature_id: item.matched ? item.creature_id : undefined,
      name: item.name,
      kills,
    });
  }
  return adjustments;
}

function hasPreviewAdjustments(items: HuntPreviewItem[], values: Record<string, string>): boolean {
  return items.some((item) => {
    const value = values[huntItemKey(item)] ?? String(huntItemKills(item));
    return Number(value) !== huntItemKills(item);
  });
}


createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <ThemeProvider><RecoveryBoundary><PwaProvider><OnlineGate><App /></OnlineGate></PwaProvider></RecoveryBoundary></ThemeProvider>
  </React.StrictMode>,
);
