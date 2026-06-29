import {Composition} from 'remotion';
import {Scene01CandidLaugh} from './Scene01CandidLaugh';

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="Scene01CandidLaugh"
      component={Scene01CandidLaugh}
      durationInFrames={150}
      fps={30}
      width={1080}
      height={1920}
    />
  );
};
