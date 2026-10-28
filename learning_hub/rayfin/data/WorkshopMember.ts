import { authenticated, entity, text, uuid } from "@microsoft/rayfin-core";

@entity()
@authenticated("read", { policy: (claims, item) => claims.sub.eq(item.subject) })
export class WorkshopMember {
  @uuid() id!: string;
  @text({ max: 256 }) subject!: string;
}
