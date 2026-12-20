import { useEffect, useState } from "react";
import { getLeague, listLeagues, type LeagueDetail, type LeagueSummary } from "../api/client";
import type { Action, Settings } from "./scenario";

export function useLeague({ leagueId, teamId }: Settings, dispatch: (action: Action) => void) {
  const [leagues, setLeagues] = useState<LeagueSummary[]>([]);
  const [detail, setDetail] = useState<LeagueDetail | null>(null);
  const [listError, setListError] = useState<string | null>(null);
  const [detailError, setDetailError] = useState<string | null>(null);
  // Hide the old options immediately, before the next effect runs.
  const league = detail?.league_id === leagueId ? detail : null;

  useEffect(() => {
    let active = true;
    listLeagues().then(
      (items) => { if (active) setLeagues(items); },
      (e: Error) => { if (active) setListError(e.message); },
    );
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (leagueId === null && leagues.length) {
      dispatch({ type: "setLeague", leagueId: leagues[0].league_id });
    }
  }, [leagueId, leagues, dispatch]);

  useEffect(() => {
    setDetail(null);
    setDetailError(null);
    if (leagueId === null) return;
    let active = true;
    getLeague(leagueId).then(
      (value) => { if (active) setDetail(value); },
      (e: Error) => { if (active) setDetailError(e.message); },
    );
    return () => { active = false; };
  }, [leagueId]);

  useEffect(() => {
    if (teamId === null && league?.teams.length) {
      dispatch({ type: "setTeam", teamId: league.teams[0].team_id });
    }
  }, [league, teamId, dispatch]);

  return { leagues, league, leagueError: detailError ?? listError };
}
