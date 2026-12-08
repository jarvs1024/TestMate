/** 指南与反馈 API —— 后端 /api/v1/feedback/*.
 *
 * 指南本身匿名可读, 但提交要求登录 (反馈要能对应到人、方便跟进);
 * 列表与处理仅管理员可调用.
 */
import request from '@/utils/request';

export type GuideFeedbackKind = 'share' | 'stuck' | 'suggest';
export type GuideFeedbackStatus = 'new' | 'done';

export interface GuideFeedback {
  id: number;
  kind: GuideFeedbackKind;
  guide_title: string;
  guide_path: string;
  content: string;
  user_id: number | null;
  username: string;
  role: string;
  status: GuideFeedbackStatus;
  created_at: string | null;
}

export interface GuideFeedbackPage {
  items: GuideFeedback[];
  total: number;
  /** 全库待处理数 (不受当前筛选影响) */
  pending: number;
}

export interface GuideFeedbackCreate {
  kind: GuideFeedbackKind;
  guide_title: string;
  guide_path: string;
  content: string;
}

export async function submitGuideFeedback(payload: GuideFeedbackCreate): Promise<GuideFeedback> {
  return (await request.post('/feedback', payload)) as GuideFeedback;
}

export async function listGuideFeedback(
  params: { kind?: string; status?: string; limit?: number; offset?: number } = {},
): Promise<GuideFeedbackPage> {
  return (await request.get('/feedback', { params })) as GuideFeedbackPage;
}

export async function updateGuideFeedbackStatus(
  id: number,
  status: GuideFeedbackStatus,
): Promise<GuideFeedback> {
  return (await request.patch(`/feedback/${id}`, { status })) as GuideFeedback;
}