import type { CompletenessStatus, DevelopmentStatus, ModelCategory } from './registry.ts';

export type MilestoneStage =
  | 'Research & Spec'
  | 'Parametric CAD'
  | 'Static Visual Freeze'
  | 'Interference & Clearance QA'
  | 'Motion & Animation Baking'
  | 'Preview Lab Review'
  | '4212PistonEngine Release';

export type MilestoneState = 'done' | 'in_progress' | 'blocked' | 'remaining' | 'waived';

export interface PipelineMilestone {
  stage: MilestoneStage;
  state: MilestoneState;
  date?: string;
  summary: string;
  evidence?: string;
  issueNumber?: number;
}

export interface PipelineTaskItem {
  title: string;
  category: 'done' | 'remaining' | 'blocker';
  date?: string;
  issueNumber?: number;
  detail?: string;
}

export interface PipelineModelRecord {
  id: string;
  name: string;
  designation: string;
  category: ModelCategory;
  status: DevelopmentStatus;
  /** Linked model ID in models.json if an interactive 3D preview is already staged. */
  previewModelId?: string;
  currentStage: MilestoneStage;
  progressPercent: number;
  lastUpdated: string;
  evidenceSummary: string;
  completeness: CompletenessStatus;
  milestones: PipelineMilestone[];
  completedItems: PipelineTaskItem[];
  remainingItems: PipelineTaskItem[];
  relatedIssues: number[];
}

export interface DevelopmentPipeline {
  schema: 'medis.dev-pipeline/v1';
  updatedAt: string;
  repository: string;
  workflowStages: MilestoneStage[];
  models: PipelineModelRecord[];
}

interface ActivityItem {
  number: number;
  title: string;
  labels: string[];
  url: string;
}

export interface PipelineActivity {
  generatedAt: string;
  recentChanges: (ActivityItem & { mergedAt: string })[];
  roadmap: (ActivityItem & { updatedAt: string })[];
}
